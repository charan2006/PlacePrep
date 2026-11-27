import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle,
  ClipboardCheck,
  Clock,
  Loader2,
  Plus,
  Trophy,
} from 'lucide-react'
import { api } from '../services/api'
import { getErrorMessage } from '../lib/errors'
import type { MockExam } from '../types'
import toast from 'react-hot-toast'

const statusStyles: Record<MockExam['status'], string> = {
  scheduled: 'bg-blue-100 text-blue-700',
  'in-progress': 'bg-yellow-100 text-yellow-800',
  completed: 'bg-green-100 text-green-700',
  expired: 'bg-gray-200 text-gray-600',
}

const statusLabels: Record<MockExam['status'], string> = {
  scheduled: 'Ready to start',
  'in-progress': 'In progress',
  completed: 'Completed',
  expired: 'Expired',
}

export default function Exams() {
  const navigate = useNavigate()
  const [exams, setExams] = useState<MockExam[]>([])
  const [loading, setLoading] = useState(true)
  const [generating, setGenerating] = useState(false)

  const loadExams = async () => {
    try {
      setExams(await api.getExams())
    } catch (error) {
      toast.error(getErrorMessage(error, 'Failed to load exams'))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void loadExams()
  }, [])

  const generateExam = async (questionCount: number) => {
    setGenerating(true)
    try {
      const exam = await api.generateExam({ question_count: questionCount })
      toast.success(`Created a ${questionCount}-question mock exam`)
      navigate(`/exam/${exam.id}`)
    } catch (error) {
      toast.error(getErrorMessage(error, 'Failed to generate exam'))
    } finally {
      setGenerating(false)
    }
  }

  const bestScore = exams.reduce(
    (best, exam) => Math.max(best, exam.overall_score || 0),
    0
  )
  const completed = exams.filter((exam) => exam.status === 'completed').length

  return (
    <div className="space-y-8">
      <div className="study-header flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <p className="study-label">Timed practice</p>
          <h1 className="text-3xl font-bold text-gray-900">Mock Exams</h1>
          <p className="text-gray-600 mt-1">
            Timed, full interview-style exams with instant grading and feedback.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            onClick={() => generateExam(5)}
            disabled={generating}
            className="btn-secondary"
          >
            {generating ? (
              <Loader2 className="w-4 h-4 mr-2 animate-spin" />
            ) : (
              <Plus className="w-4 h-4 mr-2" />
            )}
            Quick exam (5)
          </button>
          <button
            onClick={() => generateExam(10)}
            disabled={generating}
            className="btn-primary"
          >
            {generating ? (
              <Loader2 className="w-4 h-4 mr-2 animate-spin" />
            ) : (
              <ClipboardCheck className="w-4 h-4 mr-2" />
            )}
            New mock exam (10)
          </button>
        </div>
      </div>

      {!loading && exams.length > 0 && (
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div className="card p-5 flex items-center gap-3">
            <div className="w-11 h-11 rounded-xl bg-primary-100 flex items-center justify-center">
              <ClipboardCheck className="w-5 h-5 text-primary-600" />
            </div>
            <div>
              <p className="text-2xl font-bold text-gray-900">{exams.length}</p>
              <p className="text-sm text-gray-500">Exams taken</p>
            </div>
          </div>
          <div className="card p-5 flex items-center gap-3">
            <div className="w-11 h-11 rounded-xl bg-green-100 flex items-center justify-center">
              <CheckCircle className="w-5 h-5 text-green-600" />
            </div>
            <div>
              <p className="text-2xl font-bold text-gray-900">{completed}</p>
              <p className="text-sm text-gray-500">Completed</p>
            </div>
          </div>
          <div className="card p-5 flex items-center gap-3">
            <div className="w-11 h-11 rounded-xl bg-purple-100 flex items-center justify-center">
              <Trophy className="w-5 h-5 text-purple-600" />
            </div>
            <div>
              <p className="text-2xl font-bold text-gray-900">{bestScore.toFixed(1)}%</p>
              <p className="text-sm text-gray-500">Best score</p>
            </div>
          </div>
        </div>
      )}

      {loading ? (
        <div className="flex items-center justify-center h-64">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600" />
        </div>
      ) : exams.length === 0 ? (
        <div className="card p-12 text-center">
          <div className="w-16 h-16 rounded-full bg-primary-100 flex items-center justify-center mx-auto mb-4">
            <ClipboardCheck className="w-8 h-8 text-primary-600" />
          </div>
          <h2 className="text-xl font-semibold text-gray-900 mb-2">No mock exams yet</h2>
          <p className="text-gray-600 mb-6 max-w-md mx-auto">
            Generate an exam calibrated to your question bank and practice under real time
            pressure.
          </p>
          <button
            onClick={() => generateExam(10)}
            disabled={generating}
            className="btn-primary px-6"
          >
            {generating ? 'Generating...' : 'Generate my first exam'}
          </button>
        </div>
      ) : (
        <div className="space-y-3">
          {exams.map((exam) => {
            const isActionable = exam.status === 'scheduled' || exam.status === 'in-progress'
            return (
              <div key={exam.id} className="card p-5 flex flex-col sm:flex-row sm:items-center gap-4">
                <div className="w-12 h-12 rounded-xl bg-gray-100 flex items-center justify-center flex-shrink-0">
                  {exam.status === 'completed' ? (
                    <CheckCircle className="w-6 h-6 text-green-600" />
                  ) : exam.status === 'in-progress' ? (
                    <AlertTriangle className="w-6 h-6 text-yellow-600" />
                  ) : (
                    <ClipboardCheck className="w-6 h-6 text-gray-500" />
                  )}
                </div>

                <div className="flex-1 min-w-0">
                  <div className="flex flex-wrap items-center gap-2 mb-1">
                    <h2 className="font-semibold text-gray-900">
                      {exam.questions.length}-question mock exam
                    </h2>
                    <span className={`badge ${statusStyles[exam.status]}`}>
                      {statusLabels[exam.status]}
                    </span>
                  </div>
                  <div className="flex flex-wrap items-center gap-3 text-sm text-gray-500">
                    <span className="inline-flex items-center gap-1">
                      <Clock className="w-4 h-4" />
                      {exam.time_limit_minutes} min
                    </span>
                    <span>
                      Created {new Date(exam.created_at).toLocaleDateString()}
                    </span>
                    {exam.status === 'completed' && (
                      <span className="font-medium text-gray-700">
                        Score: {(exam.overall_score || 0).toFixed(1)}%
                      </span>
                    )}
                  </div>
                </div>

                <Link
                  to={
                    exam.status === 'completed'
                      ? `/exam/${exam.id}/results`
                      : `/exam/${exam.id}`
                  }
                  className={isActionable ? 'btn-primary' : 'btn-secondary'}
                >
                  {exam.status === 'completed'
                    ? 'View results'
                    : exam.status === 'in-progress'
                    ? 'Resume exam'
                    : 'Start exam'}
                  <ArrowRight className="w-4 h-4 ml-2" />
                </Link>
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
