import { useEffect, useMemo, useRef, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import Editor from '@monaco-editor/react'
import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle,
  ChevronLeft,
  ChevronRight,
  Clock,
  Code2,
  Flag,
  ListChecks,
  Play,
} from 'lucide-react'
import { api } from '../services/api'
import { getErrorMessage } from '../lib/errors'
import {
  LANGUAGES,
  monacoLanguage,
  starterFor,
} from '../lib/codeTemplates'
import type { LanguageId } from '../lib/codeTemplates'
import type { MockExam, Question } from '../types'
import { useThemeStore } from '../stores/themeStore'
import toast from 'react-hot-toast'

interface StoredAnswer {
  code: string
  language: LanguageId
}

interface ExamDraft {
  answers: Record<string, StoredAnswer>
  submitted: string[]
}

function draftKey(examId: string | undefined): string {
  return `placeprep.exam.${examId || 'unknown'}`
}

function readDraft(examId: string | undefined): ExamDraft {
  try {
    const raw = sessionStorage.getItem(draftKey(examId))
    if (raw) {
      const parsed = JSON.parse(raw) as ExamDraft
      return {
        answers: parsed.answers || {},
        submitted: parsed.submitted || [],
      }
    }
  } catch {
    // Ignore malformed drafts and start clean.
  }
  return { answers: {}, submitted: [] }
}

function formatTime(totalSeconds: number): string {
  const hours = Math.floor(totalSeconds / 3600)
  const minutes = Math.floor((totalSeconds % 3600) / 60)
  const seconds = totalSeconds % 60
  return [hours, minutes, seconds]
    .map((part) => part.toString().padStart(2, '0'))
    .join(':')
}

export default function ExamInterface() {
  const mode = useThemeStore(s => s.mode)
  const { examId } = useParams()
  const navigate = useNavigate()

  const initialDraft = useMemo(() => readDraft(examId), [examId])
  const [exam, setExam] = useState<MockExam | null>(null)
  const [questions, setQuestions] = useState<Question[]>([])
  const [currentQuestionIndex, setCurrentQuestionIndex] = useState(0)
  const [language, setLanguage] = useState<LanguageId>('python')
  const [code, setCode] = useState('')
  const [answers, setAnswers] = useState<Record<string, StoredAnswer>>(
    initialDraft.answers
  )
  const [submittedQuestions, setSubmittedQuestions] = useState<Set<string>>(
    new Set(initialDraft.submitted)
  )
  const [loading, setLoading] = useState(true)
  const [starting, setStarting] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [timeRemaining, setTimeRemaining] = useState(0)
  const [examEnded, setExamEnded] = useState(false)
  const [showSubmitConfirm, setShowSubmitConfirm] = useState(false)
  const [mobilePanel, setMobilePanel] = useState<'problem' | 'editor'>('problem')

  const submitExamRef = useRef<() => Promise<void>>(async () => undefined)
  const timeUpHandledRef = useRef(false)

  useEffect(() => {
    try {
      const draft: ExamDraft = {
        answers,
        submitted: Array.from(submittedQuestions),
      }
      sessionStorage.setItem(draftKey(examId), JSON.stringify(draft))
    } catch {
      // Draft persistence is best-effort.
    }
  }, [answers, submittedQuestions, examId])

  useEffect(() => {
    let cancelled = false
    if (!examId) {
      setLoading(false)
      return
    }

    const fetchExam = async () => {
      try {
        const data = await api.getExam(examId)
        if (cancelled) return
        if (data.exam.status === 'completed') {
          navigate(`/exam/${examId}/results`, { replace: true })
          return
        }
        setExam(data.exam)
        setQuestions(data.questions)
        if (data.questions[0]) {
          const saved = initialDraft.answers[data.questions[0].id]
          if (saved) {
            setCode(saved.code)
            setLanguage(saved.language)
          } else {
            setCode(starterFor(data.questions[0].starter_code, 'python'))
          }
        }
      } catch (error) {
        if (!cancelled) {
          toast.error(getErrorMessage(error, 'Failed to load exam'))
          navigate('/exams')
        }
      } finally {
        if (!cancelled) setLoading(false)
      }
    }

    void fetchExam()
    return () => {
      cancelled = true
    }
  }, [examId, navigate, initialDraft])

  useEffect(() => {
    const question = questions[currentQuestionIndex]
    if (!question) return
    const saved = answers[question.id]
    if (saved) {
      setCode(saved.code)
      setLanguage(saved.language)
    } else if (!code) {
      setCode(starterFor(question.starter_code, language))
    }
    // Only reload when the active question changes.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [currentQuestionIndex, questions])

  useEffect(() => {
    if (!exam?.started_at || examEnded) return
    const endTime =
      new Date(exam.started_at).getTime() + exam.time_limit_minutes * 60 * 1000

    const updateTimer = () => {
      const remaining = Math.max(0, Math.floor((endTime - Date.now()) / 1000))
      setTimeRemaining(remaining)
      if (remaining <= 0 && !timeUpHandledRef.current) {
        timeUpHandledRef.current = true
        setExamEnded(true)
        toast.error('Time is up! Submitting your exam...')
        void submitExamRef.current()
      }
    }

    updateTimer()
    const timer = window.setInterval(updateTimer, 1000)
    return () => window.clearInterval(timer)
  }, [exam?.started_at, exam?.time_limit_minutes, examEnded])

  const saveCurrentAnswer = () => {
    const question = questions[currentQuestionIndex]
    if (!question) return
    setAnswers((previous) => ({
      ...previous,
      [question.id]: { code, language },
    }))
  }

  const startExam = async () => {
    if (!examId) return
    setStarting(true)
    try {
      await api.startExam(examId)
      const data = await api.getExam(examId)
      setExam(data.exam)
      setQuestions(data.questions)
      if (data.questions[0]) {
        setCode(starterFor(data.questions[0].starter_code, language))
      }
      setMobilePanel('problem')
      toast.success('Exam started. Timer is running.')
    } catch (error) {
      toast.error(getErrorMessage(error, 'Failed to start exam'))
    } finally {
      setStarting(false)
    }
  }

  const goToQuestion = (index: number) => {
    saveCurrentAnswer()
    setCurrentQuestionIndex(index)
  }

  const goNext = () => {
    if (currentQuestionIndex < questions.length - 1) {
      goToQuestion(currentQuestionIndex + 1)
    }
  }

  const goPrev = () => {
    if (currentQuestionIndex > 0) {
      goToQuestion(currentQuestionIndex - 1)
    }
  }

  const markSubmitted = (questionId: string) => {
    setSubmittedQuestions((previous) => new Set(previous).add(questionId))
  }

  const submitCurrentQuestion = async () => {
    const question = questions[currentQuestionIndex]
    if (!question || !code.trim() || !examId) return

    setSubmitting(true)
    try {
      await api.submitExamAnswer(examId, question.id, code, language)
      markSubmitted(question.id)
      toast.success('Answer submitted')
    } catch (error) {
      const message = getErrorMessage(error, 'Submission failed')
      if (message.toLowerCase().includes('already submitted')) {
        markSubmitted(question.id)
        toast(message, { icon: 'ℹ️' })
      } else {
        toast.error(message)
      }
    } finally {
      setSubmitting(false)
    }
  }

  const handleCodeChange = (value: string) => {
    setCode(value)
    const question = questions[currentQuestionIndex]
    if (question) {
      setAnswers((previous) => ({
        ...previous,
        [question.id]: { code: value, language },
      }))
    }
  }

  const handleLanguageChange = (nextLanguage: LanguageId) => {
    setLanguage(nextLanguage)
    const question = questions[currentQuestionIndex]
    if (!question) return
    const saved = answers[question.id]
    if (saved && saved.language === nextLanguage) {
      setCode(saved.code)
    } else {
      setCode(starterFor(question.starter_code, nextLanguage))
    }
  }

  const submitExam = async () => {
    if (!examId) return
    setShowSubmitConfirm(false)
    setSubmitting(true)
    try {
      const mergedAnswers: Record<string, StoredAnswer> = {
        ...answers,
        ...(questions[currentQuestionIndex]
          ? {
              [questions[currentQuestionIndex].id]: { code, language },
            }
          : {}),
      }

      for (const question of questions) {
        const answer = mergedAnswers[question.id]
        if (!answer?.code.trim() || submittedQuestions.has(question.id)) continue
        try {
          await api.submitExamAnswer(examId, question.id, answer.code, answer.language)
        } catch (error) {
          const message = getErrorMessage(error, '')
          if (!message.toLowerCase().includes('already submitted')) {
            console.error('Failed to submit answer', question.id, error)
          }
        }
      }

      await api.completeExam(examId)
      sessionStorage.removeItem(draftKey(examId))
      toast.success('Exam submitted')
      navigate(`/exam/${examId}/results`)
    } catch (error) {
      const message = getErrorMessage(error, 'Failed to submit exam')
      toast.error(message)
      if (message.toLowerCase().includes('already completed')) {
        navigate(`/exam/${examId}/results`)
      }
    } finally {
      setSubmitting(false)
    }
  }

  submitExamRef.current = submitExam

  const currentQuestion = questions[currentQuestionIndex]
  const answeredCount = Object.values(answers).filter((answer) =>
    answer.code.trim()
  ).length
  const submittedCount = submittedQuestions.size
  const questionCount = questions.length || exam?.questions.length || 0

  if (loading) {
    return (
      <div className="flex items-center justify-center h-[60vh]">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600" />
      </div>
    )
  }

  if (!exam) {
    return (
      <div className="max-w-3xl mx-auto text-center py-16">
        <h1 className="text-2xl font-bold text-gray-900 mb-4">Exam not found</h1>
        <button onClick={() => navigate('/exams')} className="btn-primary">
          <ArrowLeft className="w-4 h-4 mr-2" />
          Back to Exams
        </button>
      </div>
    )
  }

  if (exam.status === 'scheduled') {
    return (
      <div className="max-w-2xl mx-auto text-center py-12">
        <div className="w-20 h-20 rounded-full bg-primary-100 flex items-center justify-center mx-auto mb-6">
          <Flag className="w-10 h-10 text-primary-600" />
        </div>
        <h1 className="text-3xl font-bold text-gray-900 mb-4">Mock Exam Ready</h1>
        <p className="text-gray-600 mb-8 max-w-md mx-auto">
          This exam contains <strong>{questionCount} questions</strong> with a time limit of{' '}
          <strong>{exam.time_limit_minutes} minutes</strong>. Once started, the timer cannot
          be paused.
        </p>

        <div className="card p-6 text-left mb-8">
          <h3 className="font-semibold text-gray-900 mb-4">Exam Rules</h3>
          <ul className="space-y-2 text-sm text-gray-600">
            <li className="flex items-center gap-2">
              <CheckCircle className="w-4 h-4 text-green-500" />
              Timer starts immediately and cannot be paused
            </li>
            <li className="flex items-center gap-2">
              <CheckCircle className="w-4 h-4 text-green-500" />
              You can navigate between questions freely
            </li>
            <li className="flex items-center gap-2">
              <CheckCircle className="w-4 h-4 text-green-500" />
              Code is saved locally as you type
            </li>
            <li className="flex items-center gap-2">
              <CheckCircle className="w-4 h-4 text-green-500" />
              Submit individual answers or finish the whole exam
            </li>
            <li className="flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-yellow-500" />
              Exam auto-submits when time expires
            </li>
          </ul>
        </div>

        <button
          onClick={startExam}
          disabled={starting}
          className="btn-primary px-8 py-3 text-lg"
        >
          {starting ? (
            <span className="flex items-center justify-center gap-2">
              <Play className="w-5 h-5 animate-spin" />
              Starting...
            </span>
          ) : (
            <>
              <Play className="w-5 h-5 mr-2" />
              Start Exam
            </>
          )}
        </button>
      </div>
    )
  }

  if (exam.status === 'completed') {
    return (
      <div className="max-w-3xl mx-auto text-center py-16">
        <h1 className="text-2xl font-bold text-gray-900 mb-4">Exam completed</h1>
        <button
          onClick={() => navigate(`/exam/${exam.id}/results`)}
          className="btn-primary"
        >
          View results
        </button>
      </div>
    )
  }

  return (
    <div className="flex flex-col h-[calc(100vh-8rem)] min-h-[640px]">
      <header className="card card-soft mb-3 shrink-0">
        <div className="px-4 py-3 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div className="flex items-center gap-3">
            <button
              onClick={() => navigate('/exams')}
              className="p-2 rounded-lg hover:bg-gray-100 text-gray-500"
              aria-label="Back to exams"
            >
              <ArrowLeft className="w-5 h-5" />
            </button>
            <div>
              <h1 className="font-semibold text-gray-900">Mock Exam</h1>
              <p className="text-sm text-gray-500">
                {questionCount} questions · {exam.time_limit_minutes} minutes ·{' '}
                {submittedCount}/{questionCount} submitted
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div
              className={`flex items-center gap-2 px-3 py-2 rounded-lg ${
                timeRemaining < 300
                  ? 'bg-red-50 text-red-700'
                  : timeRemaining < 600
                  ? 'bg-yellow-50 text-yellow-700'
                  : 'bg-gray-50 text-gray-700'
              }`}
            >
              <Clock className="w-5 h-5" />
              <span className="font-mono text-lg font-semibold tabular-nums">
                {formatTime(timeRemaining)}
              </span>
            </div>
            <button
              onClick={() => setShowSubmitConfirm(true)}
              disabled={submitting}
              className="btn-danger"
            >
              Finish Exam
            </button>
          </div>
        </div>

        <div className="px-4 pb-3 border-t border-gray-100 pt-3">
          <div className="flex items-center gap-2 overflow-x-auto pb-1">
            {questions.map((question, index) => {
              const isAnswered = Boolean(answers[question.id]?.code.trim())
              const isSubmitted = submittedQuestions.has(question.id)
              const isCurrent = index === currentQuestionIndex

              let style = 'bg-gray-100 text-gray-600'
              if (isCurrent) style = 'bg-primary-600 text-white'
              else if (isSubmitted) style = 'bg-green-600 text-white'
              else if (isAnswered) style = 'bg-blue-100 text-blue-700'

              return (
                <button
                  key={question.id}
                  onClick={() => goToQuestion(index)}
                  className={`flex-shrink-0 w-10 h-10 rounded-lg font-medium transition-all hover:opacity-80 ${style}`}
                >
                  {index + 1}
                </button>
              )
            })}
          </div>
        </div>
      </header>

      <div className="flex lg:hidden items-center gap-2 mb-3">
        <button
          onClick={() => setMobilePanel('problem')}
          className={`flex-1 rounded-lg px-3 py-2 text-sm font-medium ${
            mobilePanel === 'problem'
              ? 'bg-primary-600 text-white'
              : 'bg-white border border-gray-200 text-gray-600'
          }`}
        >
          Problem
        </button>
        <button
          onClick={() => setMobilePanel('editor')}
          className={`flex-1 rounded-lg px-3 py-2 text-sm font-medium ${
            mobilePanel === 'editor'
              ? 'bg-primary-600 text-white'
              : 'bg-white border border-gray-200 text-gray-600'
          }`}
        >
          Code
        </button>
      </div>

      <div className="flex-1 min-h-0 flex flex-col lg:flex-row gap-3">
        <div
          className={`${
            mobilePanel === 'problem' ? 'flex' : 'hidden'
          } lg:flex w-full lg:w-1/2 bg-white border border-gray-200 rounded-xl flex-col min-h-0`}
        >
          {currentQuestion ? (
            <>
              <div className="p-4 border-b border-gray-200">
                <div className="flex items-center gap-2 mb-2">
                  <span
                    className={`badge ${
                      currentQuestion.difficulty === 'easy'
                        ? 'badge-easy'
                        : currentQuestion.difficulty === 'medium'
                        ? 'badge-medium'
                        : 'badge-hard'
                    }`}
                  >
                    {currentQuestion.difficulty}
                  </span>
                  <span className="badge bg-gray-100 text-gray-700">
                    {currentQuestion.topic}
                  </span>
                  {submittedQuestions.has(currentQuestion.id) && (
                    <span className="badge badge-completed ml-auto">
                      <CheckCircle className="w-3 h-3 mr-1" />
                      Submitted
                    </span>
                  )}
                </div>
                <h2 className="text-xl font-bold text-gray-900">{currentQuestion.title}</h2>
              </div>

              <div className="flex-1 overflow-y-auto p-4 space-y-5">
                <p className="text-gray-600 whitespace-pre-wrap">
                  {currentQuestion.description}
                </p>

                {currentQuestion.constraints && (
                  <div>
                    <h3 className="font-medium text-gray-900 mb-2">Constraints</h3>
                    <p className="text-sm text-gray-600 bg-gray-50 p-3 rounded">
                      {currentQuestion.constraints}
                    </p>
                  </div>
                )}

                {currentQuestion.examples.length > 0 && (
                  <div>
                    <h3 className="font-medium text-gray-900 mb-2">Examples</h3>
                    <div className="space-y-2">
                      {currentQuestion.examples.map((example, index) => (
                        <div key={index} className="bg-gray-50 p-3 rounded text-sm">
                          <p className="font-mono break-all">
                            <strong>Input:</strong> {JSON.stringify(example.input)}
                          </p>
                          <p className="font-mono break-all">
                            <strong>Output:</strong> {JSON.stringify(example.output)}
                          </p>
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
            </>
          ) : (
            <div className="flex-1 flex flex-col items-center justify-center p-8 text-center">
              <AlertTriangle className="w-10 h-10 text-yellow-500 mb-3" />
              <p className="text-gray-600">
                No questions were found for this exam. Try generating a new one.
              </p>
            </div>
          )}
        </div>

        <div
          className={`${
            mobilePanel === 'editor' ? 'flex' : 'hidden'
          } lg:flex w-full lg:w-1/2 bg-white border border-gray-200 rounded-xl flex-col min-h-0`}
        >
          <div className="flex items-center gap-2 p-3 bg-gray-50 border-b border-gray-200 rounded-t-xl">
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
            <div className="flex-1" />
          </div>

          <div className="flex-1 min-h-[280px]">
            <Editor
              height="100%"
              language={monacoLanguage(language)}
              theme={mode === 'dark' ? 'vs-dark' : 'light'}
              value={code}
              onChange={(value) => handleCodeChange(value ?? '')}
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
          </div>

          <div className="p-3 bg-gray-50 border-t border-gray-200 flex items-center justify-between gap-2 flex-wrap rounded-b-xl">
            <div className="flex items-center gap-2">
              <button
                onClick={goPrev}
                disabled={currentQuestionIndex === 0}
                className="btn-secondary text-sm"
              >
                <ChevronLeft className="w-4 h-4 mr-1" />
                Previous
              </button>
              <button
                onClick={goNext}
                disabled={currentQuestionIndex >= questions.length - 1}
                className="btn-secondary text-sm"
              >
                Next
                <ChevronRight className="w-4 h-4 ml-1" />
              </button>
            </div>

            <button
              onClick={submitCurrentQuestion}
              disabled={
                submitting ||
                !code.trim() ||
                submittedQuestions.has(currentQuestion?.id || '')
              }
              className="btn-primary"
            >
              {submitting ? (
                <span className="flex items-center gap-2">
                  <Play className="w-4 h-4 animate-spin" />
                  Submitting...
                </span>
              ) : submittedQuestions.has(currentQuestion?.id || '') ? (
                'Answer submitted'
              ) : (
                'Submit answer'
              )}
            </button>
          </div>
        </div>
      </div>

      {showSubmitConfirm && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="bg-white rounded-xl p-6 max-w-md w-full">
            <div className="flex items-center gap-3 mb-4">
              <div className="w-12 h-12 rounded-full bg-yellow-100 flex items-center justify-center">
                <AlertTriangle className="w-6 h-6 text-yellow-600" />
              </div>
              <h3 className="text-lg font-semibold text-gray-900">Finish exam?</h3>
            </div>
            <p className="text-gray-600 mb-6">
              You have answered <strong>{answeredCount}</strong> of{' '}
              <strong>{questions.length}</strong> questions and submitted{' '}
              <strong>{submittedCount}</strong>. Unsubmitted answers in the editor will be
              graded automatically. This cannot be undone.
            </p>
            <div className="flex gap-3 justify-end">
              <button
                onClick={() => setShowSubmitConfirm(false)}
                className="btn-secondary flex-1"
              >
                Continue exam
              </button>
              <button
                onClick={submitExam}
                disabled={submitting}
                className="btn-danger flex-1"
              >
                {submitting ? (
                  <span className="flex items-center justify-center gap-2">
                    <ListChecks className="w-4 h-4 animate-spin" />
                    Submitting...
                  </span>
                ) : (
                  'Finish exam'
                )}
              </button>
            </div>
          </div>
        </div>
      )}

      {examEnded && !showSubmitConfirm && submitting && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="bg-white rounded-xl p-6 max-w-sm w-full text-center">
            <Clock className="w-8 h-8 text-red-500 mx-auto mb-3" />
            <p className="font-medium text-gray-900">Time is up</p>
            <p className="text-sm text-gray-600 mt-1">
              Grading your submitted answers. This will only take a moment.
            </p>
          </div>
        </div>
      )}
    </div>
  )
}
