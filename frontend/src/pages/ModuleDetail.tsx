import { useEffect, useState } from 'react'
import { useParams, useNavigate, Link } from 'react-router-dom'
import {
  BookOpen, CheckCircle, Clock, Target, Play,
  ArrowLeft, ArrowRight, ChevronDown, ChevronUp, Code2
} from 'lucide-react'
import { api } from '../services/api'
import { loadProgramOverview } from '../lib/programOverview'
import { getErrorMessage } from '../lib/errors'
import { getSelectedProgramId, setSelectedProgramId } from '../lib/selectedProgram'
import type { Question, ModuleWithQuestions } from '../types'
import toast from 'react-hot-toast'

export default function ModuleDetail() {
  const { week } = useParams()
  const navigate = useNavigate()

  const [moduleData, setModuleData] = useState<ModuleWithQuestions | null>(null)
  const [loading, setLoading] = useState(true)
  const [expandedQuestions, setExpandedQuestions] = useState<Set<string>>(new Set())

  useEffect(() => {
    let active = true
    const fetchModule = async () => {
      setLoading(true)
      try {
        const { program, modules } = await loadProgramOverview(getSelectedProgramId())
        if (!active) return
        if (!program) {
          navigate('/onboarding')
          return
        }
        setSelectedProgramId(program.id)

        const targetModule = modules.find(m => m.week_number === parseInt(week || '1'))

        if (!targetModule) {
          navigate('/program')
          return
        }

        const data = await api.getModuleWithQuestions(targetModule.id)
        if (active) setModuleData(data)
      } catch (error) {
        if (active) toast.error(getErrorMessage(error, 'Failed to load module'))
      } finally {
        if (active) setLoading(false)
      }
    }
    fetchModule()
    return () => { active = false }
  }, [week, navigate])

  const toggleQuestion = (questionId: string) => {
    const newSet = new Set(expandedQuestions)
    if (newSet.has(questionId)) {
      newSet.delete(questionId)
    } else {
      newSet.add(questionId)
    }
    setExpandedQuestions(newSet)
  }

  const startPractice = (question: Question) => {
    const activeModule = moduleData?.module
    if (!activeModule) return
    navigate(
      `/practice/${question.id}?moduleId=${activeModule.id}&week=${activeModule.week_number}`
    )
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600" />
      </div>
    )
  }

  if (!moduleData) {
    return (
      <div className="max-w-3xl mx-auto text-center py-16">
        <h1 className="text-2xl font-bold text-gray-900 mb-4">Module not found</h1>
        <Link to="/program" className="btn-primary">
          <ArrowLeft className="w-4 h-4 mr-2" />
          Back to Program
        </Link>
      </div>
    )
  }

  const { module, questions } = moduleData

  return (
    <div className="max-w-4xl mx-auto space-y-8">
      {/* Header */}
      <div className="study-header flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
        <div>
          <Link
            to="/program"
            className="inline-flex items-center gap-2 text-sm text-gray-500 hover:text-gray-700 mb-4"
          >
            <ArrowLeft className="w-4 h-4" />
            Back to Program
          </Link>
          <div className="flex items-center gap-3 mb-2">
            <div className={`w-12 h-12 rounded-xl flex items-center justify-center ${
              module.status === 'completed' ? 'bg-green-100 text-green-600' :
              module.status === 'in-progress' ? 'bg-primary-100 text-primary-600' :
              'bg-gray-100 text-gray-400'
            }`}>
              {module.status === 'completed' ? (
                <CheckCircle className="w-6 h-6" />
              ) : (
                <BookOpen className="w-6 h-6" />
              )}
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="text-sm font-medium text-gray-500">Week {module.week_number}</span>
                {module.status === 'in-progress' && (
                  <span className="badge badge-in-progress">In Progress</span>
                )}
                {module.status === 'completed' && (
                  <span className="badge badge-completed">Completed</span>
                )}
                {module.status === 'locked' && (
                  <span className="badge badge-locked">Locked</span>
                )}
              </div>
              <h1 className="text-2xl font-bold text-gray-900">{module.title}</h1>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-4 sm:ml-auto">
          <div className="hidden sm:flex items-center gap-2 text-sm text-gray-600 bg-gray-50 px-3 py-2 rounded-lg">
            <Clock className="w-4 h-4" />
            <span>{module.estimated_hours}h estimated</span>
          </div>
          <div className="hidden sm:flex items-center gap-2 text-sm text-gray-600 bg-gray-50 px-3 py-2 rounded-lg">
            <Code2 className="w-4 h-4" />
            <span>{questions.length} questions</span>
          </div>
        </div>
      </div>

      {/* Description & Objectives */}
      <div className="card p-6">
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div>
            <h3 className="font-semibold text-gray-900 mb-3">Description</h3>
            <p className="text-gray-600">{module.description || 'No description provided.'}</p>
          </div>
          <div>
            <h3 className="font-semibold text-gray-900 mb-3">Learning Objectives</h3>
            <ul className="space-y-2">
              {module.learning_objectives.map((obj, i) => (
                <li key={i} className="flex items-start gap-2 text-sm text-gray-600">
                  <CheckCircle className="w-4 h-4 text-green-500 mt-0.5 flex-shrink-0" />
                  {obj}
                </li>
              ))}
            </ul>
          </div>
        </div>

        {/* Topics */}
        <div className="mt-6 pt-6 border-t border-gray-100">
          <h3 className="font-semibold text-gray-900 mb-3">Topics Covered</h3>
          <div className="flex flex-wrap gap-2">
            {module.topics.map((topic) => (
              <span key={topic} className="badge bg-primary-100 text-primary-700">
                {topic}
              </span>
            ))}
          </div>
        </div>
      </div>

      {/* Questions List */}
      <div>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-xl font-semibold text-gray-900">Practice Questions</h2>
          <span className="text-sm text-gray-500">
            {questions.length} questions
            {questions.length > 0 && (
              <span className="ml-2 text-gray-400">
                · all matched to: {module.topics.join(', ')}
              </span>
            )}
          </span>
        </div>

        <div className="space-y-3">
          {questions.length === 0 ? (
            <div className="card p-8 text-center text-gray-600">
              No topic-matched questions are attached yet. Regenerate your program
              or wait while we seed practice for{' '}
              <strong>{module.topics.join(', ') || 'this week'}</strong>.
            </div>
          ) : (
            questions.map((question, index) => {
              const topicOk =
                module.topics.length === 0 ||
                module.topics.some(
                  (t) =>
                    question.topic === t ||
                    question.topic.includes(t) ||
                    t.includes(question.topic)
                )
              return (
                <div key={question.id}>
                  {!topicOk && (
                    <p className="text-xs text-amber-700 bg-amber-50 border border-amber-200 rounded px-2 py-1 mb-1">
                      Topic mismatch warning: question is {question.topic}
                    </p>
                  )}
                  <QuestionCard
                    question={question}
                    index={index + 1}
                    isExpanded={expandedQuestions.has(question.id)}
                    onToggle={() => toggleQuestion(question.id)}
                    onPractice={() => startPractice(question)}
                  />
                </div>
              )
            })
          )}
        </div>
      </div>

      {/* Complete Module Button */}
      {module.status === 'in-progress' && (
        <div className="card p-6 bg-primary-50 border-primary-100">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="font-semibold text-gray-900">Ready to complete this week?</h3>
              <p className="text-gray-600 text-sm mt-1">
                Mark this module as complete to unlock the next week of your preparation program.
              </p>
            </div>
            <button
              className="btn-primary"
              onClick={async () => {
                try {
                  await api.completeModule(module.id)
                  toast.success('Week completed! Next week unlocked.')
                  navigate('/program')
                } catch (error) {
                  toast.error(getErrorMessage(error, 'Failed to complete module'))
                }
              }}
            >
              Complete Week {module.week_number}
              <ArrowRight className="w-4 h-4 ml-2" />
            </button>
          </div>
        </div>
      )}
    </div>
  )
}

// Question Card Component
interface QuestionCardProps {
  question: Question
  index: number
  isExpanded: boolean
  onToggle: () => void
  onPractice: () => void
}

function QuestionCard({ question, index, isExpanded, onToggle, onPractice }: QuestionCardProps) {
  const difficultyColors = {
    easy: 'bg-green-100 text-green-800',
    medium: 'bg-yellow-100 text-yellow-800',
    hard: 'bg-red-100 text-red-800'
  }

  const typeIcons = {
    coding: Code2,
    'system-design': Target,
    behavioral: Target,
    sql: Target,
    mcq: Target
  }

  const TypeIcon = typeIcons[question.type] || Code2

  return (
    <div className="card overflow-hidden">
      <div className="p-4">
        <div className="flex items-start gap-4">
          <div className="flex-shrink-0 w-8 h-8 rounded-lg bg-gray-100 flex items-center justify-center text-sm font-medium text-gray-600">
            {index}
          </div>

          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 mb-1">
              <h3 className="font-medium text-gray-900">{question.title}</h3>
              <span className={`badge ${difficultyColors[question.difficulty]}`}>
                {question.difficulty}
              </span>
              <span className="badge bg-gray-100 text-gray-700">
                <TypeIcon className="w-3 h-3 mr-1" />
                {question.type}
              </span>
            </div>
            <p className="text-sm text-gray-600 line-clamp-2">{question.description}</p>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={onToggle}
              className="p-2 rounded-lg hover:bg-gray-100 text-gray-500 hover:text-gray-700"
            >
              {isExpanded ? <ChevronUp className="w-5 h-5" /> : <ChevronDown className="w-5 h-5" />}
            </button>
            <button
              onClick={onPractice}
              className="btn-primary text-sm"
            >
              <Play className="w-4 h-4 mr-1" />
              Practice
            </button>
          </div>
        </div>
      </div>

      {isExpanded && (
        <div className="bg-gray-50 border-t border-gray-200 p-4 space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-sm">
            <div>
              <p className="text-gray-500">Time Limit</p>
              <p className="font-medium">{question.time_limit_minutes} minutes</p>
            </div>
            <div>
              <p className="text-gray-500">Topic</p>
              <p className="font-medium">{question.topic}</p>
            </div>
            <div>
              <p className="text-gray-500">Subtopic</p>
              <p className="font-medium">{question.subtopic || 'N/A'}</p>
            </div>
          </div>

          {question.constraints && (
            <div>
              <p className="font-medium text-gray-900 mb-2">Constraints</p>
              <p className="text-sm text-gray-600 bg-gray-100 p-3 rounded">{question.constraints}</p>
            </div>
          )}

          {question.examples && question.examples.length > 0 && (
            <div>
              <p className="font-medium text-gray-900 mb-2">Examples</p>
              <div className="space-y-2">
                {question.examples.map((ex, i) => (
                  <div key={i} className="bg-white p-3 rounded border border-gray-200 text-sm">
                    <p className="font-mono"><strong>Input:</strong> {JSON.stringify(ex.input)}</p>
                    <p className="font-mono"><strong>Output:</strong> {JSON.stringify(ex.output)}</p>
                    {ex.explanation && <p className="text-gray-500 mt-1">{ex.explanation}</p>}
                  </div>
                ))}
              </div>
            </div>
          )}

          {question.starter_code && Object.keys(question.starter_code).length > 0 && (
            <div>
              <p className="font-medium text-gray-900 mb-2">Starter Code</p>
              <div className="bg-[rgb(var(--code-bg))] rounded-xl p-3">
                <pre className="text-sm text-[rgb(var(--code-text))] overflow-x-auto">
                  {question.starter_code.python || Object.values(question.starter_code)[0]}
                </pre>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
