import { useEffect, useMemo, useRef, useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import Editor from '@monaco-editor/react'
import {
  ArrowLeft,
  CheckCircle,
  Clock,
  Code2,
  FileText,
  ListChecks,
  Play,
  RotateCcw,
  Sparkles,
  Terminal,
  XCircle,
} from 'lucide-react'
import { api } from '../services/api'
import { getErrorMessage } from '../lib/errors'
import {
  LANGUAGES,
  languageName,
  monacoLanguage,
  starterFor,
} from '../lib/codeTemplates'
import type { LanguageId } from '../lib/codeTemplates'
import type { Question, QuestionSolution, TestResult } from '../types'
import { useThemeStore } from '../stores/themeStore'
import toast from 'react-hot-toast'

type Tab = 'problem' | 'editor' | 'results' | 'solution'

const NON_CODING_TYPES = new Set(['mcq', 'behavioral', 'system-design'])

function isNonCoding(question: Question | null): boolean {
  return !!question && NON_CODING_TYPES.has(question.type)
}

function mcqOptions(question: Question | null): string[] {
  const first = question?.examples?.[0]
  if (first?.options && Array.isArray(first.options)) return first.options
  return []
}

function formatFeedback(raw?: string | null): string | null {
  if (!raw) return null
  try {
    const parsed = JSON.parse(raw) as unknown
    if (typeof parsed === 'string') return parsed
    if (parsed && typeof parsed === 'object') {
      const record = parsed as Record<string, unknown>
      const value = record.feedback || record.summary || record.explanation
      if (typeof value === 'string') return value
    }
  } catch {
    // Plain-text feedback is displayed as-is.
  }
  return raw
}

function formatClock(totalSeconds: number): string {
  const minutes = Math.floor(totalSeconds / 60)
  const seconds = totalSeconds % 60
  return `${minutes}:${seconds.toString().padStart(2, '0')}`
}

export default function PracticeEditor() {
  const mode = useThemeStore(s => s.mode)
  const { questionId } = useParams()
  const [searchParams] = useSearchParams()
  const moduleId = searchParams.get('moduleId') || undefined
  const week = searchParams.get('week')

  const [question, setQuestion] = useState<Question | null>(null)
  const [solution, setSolution] = useState<QuestionSolution | null>(null)
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [activeTab, setActiveTab] = useState<Tab>(() =>
    typeof window !== 'undefined' && window.innerWidth < 1024 ? 'problem' : 'editor'
  )
  const [language, setLanguage] = useState<LanguageId>('python')
  const [code, setCode] = useState('')
  const [selectedOption, setSelectedOption] = useState('')
  const [testResults, setTestResults] = useState<TestResult[]>([])
  const [aiFeedback, setAiFeedback] = useState<string | null>(null)
  const [sessionId, setSessionId] = useState<string | null>(null)
  const [elapsedSeconds, setElapsedSeconds] = useState(0)

  const startedAtRef = useRef<number>(Date.now())

  useEffect(() => {
    if (!sessionId) return
    startedAtRef.current = Date.now()
    const timer = window.setInterval(() => {
      setElapsedSeconds(Math.round((Date.now() - startedAtRef.current) / 1000))
    }, 1000)
    return () => window.clearInterval(timer)
  }, [sessionId])

  useEffect(() => {
    let cancelled = false
    if (!questionId) {
      setLoading(false)
      return
    }

    const fetchData = async () => {
      setLoading(true)
      try {
        const questionData = await api.getQuestion(questionId)
        if (cancelled) return
        setQuestion(questionData)
        const nonCoding = isNonCoding(questionData)
        if (nonCoding) {
          setCode('')
          setSelectedOption('')
        } else {
          setCode(starterFor(questionData.starter_code, language))
        }

        // Optional worked answers shouldn't hold up the practice session.
        setSolution(null)
        void api.getSolution(questionId).then(
          data => { if (!cancelled) setSolution(data) },
          () => { /* The editor still works without a solution. */ },
        )

        const session = await api.createPracticeSession({
          question_id: questionId,
          module_id: moduleId,
          language: nonCoding ? 'python' : language,
        })
        if (cancelled) return
        setSessionId(session.id)
        if (session.user_code && !nonCoding) setCode(session.user_code)
        if (session.user_code && nonCoding && questionData.type !== 'mcq') {
          setCode(session.user_code)
        }
      } catch (error) {
        if (!cancelled) {
          toast.error(getErrorMessage(error, 'Failed to load question'))
        }
      } finally {
        if (!cancelled) setLoading(false)
      }
    }

    void fetchData()
    return () => {
      cancelled = true
    }
    // language is intentionally read once when the session is created.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [questionId, moduleId])

  const handleSubmit = async () => {
    if (!question || !sessionId) return
    const nonCoding = isNonCoding(question)
    const payload = nonCoding
      ? question.type === 'mcq'
        ? selectedOption
        : code.trim()
      : code
    if (!payload) {
      toast.error(
        question.type === 'mcq' ? 'Select an answer' : 'Write your answer first'
      )
      return
    }
    const timeSpent = Math.max(
      elapsedSeconds,
      Math.round((Date.now() - startedAtRef.current) / 1000)
    )

    setSubmitting(true)
    try {
      const result = await api.submitPracticeSolution(
        sessionId,
        payload,
        nonCoding ? 'python' : language,
        timeSpent
      )
      setTestResults(result.test_results)
      setAiFeedback(formatFeedback(result.ai_feedback))
      setActiveTab('results')

      if (result.passed) {
        toast.success(nonCoding ? 'Answer accepted — review the model solution.' : 'All test cases passed!')
      } else {
        toast.error(
          `${result.passed_testcases}/${result.total_testcases} test cases passed`
        )
      }
    } catch (error) {
      toast.error(getErrorMessage(error, 'Submission failed'))
    } finally {
      setSubmitting(false)
    }
  }

  const handleLanguageChange = (nextLanguage: LanguageId) => {
    if (isNonCoding(question)) return
    setLanguage(nextLanguage)
    setCode(starterFor(question?.starter_code, nextLanguage))
    if (sessionId) {
      void api
        .updatePracticeSession(sessionId, { language: nextLanguage })
        .catch(() => undefined)
    }
  }

  const resetCode = () => {
    if (isNonCoding(question)) {
      setCode('')
      setSelectedOption('')
    } else {
      setCode(starterFor(question?.starter_code, language))
    }
    setTestResults([])
    setAiFeedback(null)
    setActiveTab(isNonCoding(question) ? 'problem' : 'editor')
    startedAtRef.current = Date.now()
    setElapsedSeconds(0)
  }

  const passedCount = useMemo(
    () => testResults.filter((result) => result.passed).length,
    [testResults]
  )
  const allPassed = testResults.length > 0 && passedCount === testResults.length
  const nonCoding = isNonCoding(question)
  const options = mcqOptions(question)

  if (loading) {
    return (
      <div className="flex items-center justify-center h-[60vh]">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600" />
      </div>
    )
  }

  if (!question) {
    return (
      <div className="max-w-3xl mx-auto text-center py-16">
        <h1 className="text-2xl font-bold text-gray-900 mb-4">Question not found</h1>
        <Link to="/practice" className="btn-primary">
          <ArrowLeft className="w-4 h-4 mr-2" />
          Back to Practice
        </Link>
      </div>
    )
  }

  return (
    <div className="flex flex-col gap-4 h-[calc(100vh-8rem)] min-h-[640px]">
      <div className="card card-soft p-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div className="min-w-0">
          <Link
            to={week ? `/program/${week}` : '/practice'}
            className="inline-flex items-center gap-1 text-sm text-gray-500 hover:text-gray-700 mb-1"
          >
            <ArrowLeft className="w-4 h-4" />
            {week ? `Back to Week ${week}` : 'Back to practice'}
          </Link>
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-xl font-bold text-gray-900 truncate">{question.title}</h1>
            <span
              className={`badge ${
                question.difficulty === 'easy'
                  ? 'badge-easy'
                  : question.difficulty === 'medium'
                  ? 'badge-medium'
                  : 'badge-hard'
              }`}
            >
              {question.difficulty}
            </span>
            <span className="badge bg-gray-100 text-gray-700">{question.topic}</span>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <div className="hidden sm:flex items-center gap-1.5 text-sm text-gray-500 bg-white border border-gray-200 px-3 py-2 rounded-lg">
            <Clock className="w-4 h-4" />
            {formatClock(elapsedSeconds)}
          </div>
          <button onClick={resetCode} className="btn-secondary text-sm" type="button">
            <RotateCcw className="w-4 h-4 mr-2" />
            Reset
          </button>
        </div>
      </div>

      <div className="flex border-b border-gray-200 -mb-1">
        <button
          onClick={() => setActiveTab('problem')}
          className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors lg:hidden ${
            activeTab === 'problem'
              ? 'border-primary-600 text-primary-600'
              : 'border-transparent text-gray-500 hover:text-gray-700'
          }`}
        >
          <FileText className="w-4 h-4 inline mr-1" />
          Problem
        </button>
        <button
          onClick={() => setActiveTab('editor')}
          className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
            activeTab === 'editor'
              ? 'border-primary-600 text-primary-600'
              : 'border-transparent text-gray-500 hover:text-gray-700'
          }`}
        >
          <Terminal className="w-4 h-4 inline mr-1" />
          {nonCoding ? 'Answer' : 'Editor'}
        </button>
        <button
          onClick={() => setActiveTab('results')}
          disabled={testResults.length === 0}
          className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors disabled:opacity-40 ${
            activeTab === 'results'
              ? 'border-primary-600 text-primary-600'
              : 'border-transparent text-gray-500 hover:text-gray-700'
          }`}
        >
          <ListChecks className="w-4 h-4 inline mr-1" />
          Results
          {testResults.length > 0 && (
            <span className="ml-2 px-2 py-0.5 text-xs rounded-full bg-gray-100">
              {passedCount}/{testResults.length}
            </span>
          )}
        </button>
        {solution && (
          <button
            onClick={() => setActiveTab('solution')}
            className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
              activeTab === 'solution'
                ? 'border-primary-600 text-primary-600'
                : 'border-transparent text-gray-500 hover:text-gray-700'
            }`}
          >
            <Sparkles className="w-4 h-4 inline mr-1" />
            {nonCoding ? 'Model Answer' : 'Solution'}
          </button>
        )}
      </div>

      <div className="flex-1 min-h-0 flex gap-4">
        <div
          className={`flex-1 min-w-0 flex-col bg-white border border-gray-200 rounded-xl overflow-hidden ${
            activeTab === 'editor' ? 'flex' : 'hidden lg:flex'
          }`}
        >
          <div className="flex items-center gap-2 px-3 py-2 bg-gray-50 border-b border-gray-200">
            {nonCoding ? (
              <FileText className="w-4 h-4 text-gray-500" />
            ) : (
              <>
                <Code2 className="w-4 h-4 text-gray-500" />
                <select
                  value={language}
                  onChange={(event) =>
                    handleLanguageChange(event.target.value as LanguageId)
                  }
                  className="input py-1.5 text-sm w-auto"
                >
                  {LANGUAGES.map((entry) => (
                    <option key={entry.id} value={entry.id}>
                      {entry.name}
                    </option>
                  ))}
                </select>
              </>
            )}
            <span className="text-sm font-medium text-gray-700">
              {question.type === 'mcq'
                ? 'Select an answer'
                : question.type === 'system-design'
                  ? 'Design response'
                  : 'Written answer'}
            </span>
            <span className="text-xs text-gray-500 ml-auto hidden sm:inline">
              {question.time_limit_minutes} min suggested
            </span>
          </div>

          <div className="flex-1 min-h-0 overflow-y-auto p-4">
            {nonCoding ? (
              question.type === 'mcq' ? (
                <div className="space-y-3">
                  {options.length === 0 && (
                    <p className="text-sm text-gray-500">
                      No options are available for this MCQ yet.
                    </p>
                  )}
                  {options.map((option, index) => {
                    const letter = String.fromCharCode(65 + index)
                    const isSelected = selectedOption === option
                    return (
                      <button
                        key={option}
                        type="button"
                        onClick={() => setSelectedOption(option)}
                        className={`w-full text-left rounded-lg border px-4 py-3 text-sm transition-colors ${
                          isSelected
                            ? 'border-primary-600 bg-primary-50 text-primary-800'
                            : 'border-gray-200 bg-white text-gray-700 hover:border-gray-300 hover:bg-gray-50'
                        }`}
                      >
                        <span className="font-medium mr-2">{letter}.</span>
                        {option}
                      </button>
                    )
                  })}
                </div>
              ) : (
                <textarea
                  value={code}
                  onChange={(event) => setCode(event.target.value)}
                  placeholder={
                    question.type === 'system-design'
                      ? 'Outline your design: components, APIs, data model, trade-offs...'
                      : 'Write your answer here...'
                  }
                  className="w-full h-full min-h-[280px] resize-y rounded-lg border border-gray-200 bg-white p-4 text-sm text-gray-800 focus:border-primary-500 focus:outline-none focus:ring-2 focus:ring-primary-100"
                />
              )
            ) : (
              <Editor
                height="100%"
                language={monacoLanguage(language)}
                theme={mode === 'dark' ? 'vs-dark' : 'light'}
                value={code}
                onChange={(value) => setCode(value ?? '')}
                options={{
                  minimap: { enabled: false },
                  fontSize: 14,
                  lineNumbers: 'on',
                  scrollBeyondLastLine: false,
                  automaticLayout: true,
                  tabSize: 2,
                  wordWrap: 'on',
                  bracketPairColorization: { enabled: true },
                  guides: { bracketPairs: true },
                  renderLineHighlight: 'all',
                  folding: true,
                }}
              />
            )}
          </div>

          <div className="flex items-center justify-between gap-3 px-3 py-2 bg-gray-50 border-t border-gray-200">
            <span className="text-xs text-gray-500 hidden sm:inline">
              {nonCoding
                ? question.type === 'mcq'
                  ? 'Choose the best answer, then submit.'
                  : 'Write a clear, structured answer, then submit.'
                : 'Run against every example and hidden test case.'}
            </span>
            <button
              onClick={handleSubmit}
              disabled={
                submitting ||
                !sessionId ||
                (question.type === 'mcq'
                  ? !selectedOption
                  : nonCoding
                    ? !code.trim()
                    : !code.trim())
              }
              className="btn-primary px-6 py-2 ml-auto"
              type="button"
            >
              {submitting ? (
                <span className="flex items-center gap-2">
                  <Play className="w-4 h-4 animate-spin" />
                  {nonCoding ? 'Submitting...' : 'Running...'}
                </span>
              ) : (
                <span className="flex items-center gap-2">
                  <Play className="w-4 h-4" />
                  {nonCoding ? 'Submit answer' : 'Run code'}
                </span>
              )}
            </button>
          </div>
        </div>

        <div
          className={`w-full lg:w-[400px] flex-col bg-white border border-gray-200 rounded-xl overflow-hidden ${
            activeTab === 'editor' ? 'hidden lg:flex' : 'flex'
          }`}
        >
          <div className="flex-1 overflow-y-auto p-4">
            {activeTab === 'solution' && solution ? (
              <div className="space-y-5">
                <h2 className="font-semibold text-gray-900">
                  {nonCoding ? 'Model Answer' : 'Solution & Explanation'}
                </h2>
                {solution.explanation && (
                  <div className="text-sm text-gray-600 space-y-2">
                    {solution.explanation.split('\n').map((paragraph, index) => (
                      <p key={index}>{paragraph}</p>
                    ))}
                  </div>
                )}
                {solution.solution && (
                  <pre className="bg-[rgb(var(--code-bg))] text-[rgb(var(--code-text))] text-xs rounded-xl p-4 overflow-x-auto whitespace-pre-wrap">
                    {solution.solution}
                  </pre>
                )}
                {!solution.solution && !solution.explanation && (
                  <p className="text-sm text-gray-500">
                    No worked solution is available for this question yet.
                  </p>
                )}
              </div>
            ) : activeTab === 'results' ? (
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <h2 className="font-semibold text-gray-900">Test Results</h2>
                  <span
                    className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-sm font-medium ${
                      allPassed
                        ? 'bg-green-100 text-green-700'
                        : 'bg-red-100 text-red-700'
                    }`}
                  >
                    {allPassed ? (
                      <CheckCircle className="w-4 h-4" />
                    ) : (
                      <XCircle className="w-4 h-4" />
                    )}
                    {allPassed ? 'All passed' : `${passedCount}/${testResults.length} passed`}
                  </span>
                </div>

                {aiFeedback && (
                  <div className="rounded-lg border border-primary-100 bg-primary-50 p-3 text-sm text-primary-800">
                    <p className="font-medium mb-1">Feedback</p>
                    <p className="whitespace-pre-wrap">{aiFeedback}</p>
                  </div>
                )}

                <div className="space-y-2">
                  {testResults.map((result) => (
                    <div
                      key={result.test_case}
                      className={`rounded-lg border p-3 text-sm ${
                        result.passed
                          ? 'border-green-200 bg-green-50'
                          : 'border-red-200 bg-red-50'
                      }`}
                    >
                      <div className="flex items-center justify-between mb-2">
                        <span className="font-medium">Test case {result.test_case}</span>
                        {result.passed ? (
                          <CheckCircle className="w-4 h-4 text-green-600" />
                        ) : (
                          <XCircle className="w-4 h-4 text-red-600" />
                        )}
                      </div>
                      <div className="space-y-1 text-xs font-mono">
                        <p className="break-all">
                          <span className="text-gray-500">Input: </span>
                          {JSON.stringify(result.input)}
                        </p>
                        <p className="break-all">
                          <span className="text-gray-500">Expected: </span>
                          {JSON.stringify(result.expected)}
                        </p>
                        <p className="break-all">
                          <span className="text-gray-500">Actual: </span>
                          {result.actual}
                        </p>
                      </div>
                      {result.error && (
                        <p className="mt-2 rounded bg-red-100 p-2 text-xs font-mono text-red-700 break-all">
                          {result.error}
                        </p>
                      )}
                    </div>
                  ))}
                </div>

                <p className="text-xs text-gray-500">
                  Language: {languageName(language)} · {formatClock(elapsedSeconds)} elapsed
                </p>
              </div>
            ) : (
              <div className="space-y-5">
                <div>
                  <h2 className="font-semibold text-gray-900 mb-2">Problem</h2>
                  <p className="text-sm text-gray-600 whitespace-pre-wrap">
                    {question.description}
                  </p>
                </div>

                {question.constraints && (
                  <div>
                    <h3 className="font-medium text-gray-900 mb-2">Constraints</h3>
                    <p className="text-sm text-gray-600 bg-gray-50 p-3 rounded">
                      {question.constraints}
                    </p>
                  </div>
                )}

                {question.examples.length > 0 && (
                  <div>
                    <h3 className="font-medium text-gray-900 mb-2">
                      {question.type === 'mcq' ? 'Question' : 'Examples'}
                    </h3>
                    <div className="space-y-2">
                      {question.examples.map((example, index) => (
                        <div key={index} className="bg-gray-50 p-3 rounded text-sm">
                          {example.options ? (
                            <ul className="space-y-1">
                              {example.options.map((option, optionIndex) => (
                                <li key={option} className="font-mono break-all">
                                  {String.fromCharCode(65 + optionIndex)}. {option}
                                </li>
                              ))}
                            </ul>
                          ) : (
                            <>
                              {example.input !== undefined && (
                                <p className="font-mono break-all">
                                  <strong>Input:</strong> {JSON.stringify(example.input)}
                                </p>
                              )}
                              {example.output !== undefined && (
                                <p className="font-mono break-all">
                                  <strong>Output:</strong> {JSON.stringify(example.output)}
                                </p>
                              )}
                            </>
                          )}
                          {example.explanation && (
                            <p className="text-gray-500 mt-1 text-xs">
                              {example.explanation}
                            </p>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
