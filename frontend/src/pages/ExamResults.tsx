import { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import {
  CheckCircle, XCircle, Clock, Award, TrendingUp,
  Target, Brain, ArrowLeft, Trophy, Download
} from 'lucide-react'
import { api } from '../services/api'
import { getErrorMessage } from '../lib/errors'
import { downloadJson } from '../lib/download'
import type { ExamResults, MockExam } from '../types'
import toast from 'react-hot-toast'

export default function ExamResults() {
  const { examId } = useParams()

  const [results, setResults] = useState<ExamResults | null>(null)
  const [exam, setExam] = useState<MockExam | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const fetchResults = async () => {
      try {
        const [resultsData, examData] = await Promise.all([
          api.getExamResults(examId!),
          api.getExam(examId!)
        ])
        setResults(resultsData)
        setExam(examData.exam)
      } catch (error) {
        toast.error(getErrorMessage(error, 'Failed to load results'))
      } finally {
        setLoading(false)
      }
    }
    fetchResults()
  }, [examId])

  if (loading) {
    return (
      <div className="flex items-center justify-center h-[60vh]">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600" />
      </div>
    )
  }

  if (!results) {
    return (
      <div className="max-w-3xl mx-auto text-center py-16">
        <h1 className="text-2xl font-bold text-gray-900 mb-4">Results not found</h1>
        <Link to="/dashboard" className="btn-primary">
          <ArrowLeft className="w-4 h-4 mr-2" />
          Back to Dashboard
        </Link>
      </div>
    )
  }

  const getScoreColor = (score: number) => {
    if (score >= 80) return 'text-green-600 bg-green-100'
    if (score >= 60) return 'text-yellow-600 bg-yellow-100'
    return 'text-red-600 bg-red-100'
  }

  const scoreColor = (score: number) => `rgb(var(--${score >= 80 ? 'success' : score >= 60 ? 'warning' : 'danger'}))`

  const downloadReport = () => {
    downloadJson(`exam-results-${examId || 'report'}.json`, {
      exam,
      results,
    })
  }

  const getMasteryLabel = (score: number) => {
    if (score >= 80) return 'Excellent'
    if (score >= 60) return 'Good'
    if (score >= 40) return 'Needs Work'
    return 'Critical'
  }

  return (
    <div className="max-w-4xl mx-auto space-y-8">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
        <div>
          <Link
            to="/dashboard"
            className="inline-flex items-center gap-2 text-sm text-gray-500 hover:text-gray-700 mb-4"
          >
            <ArrowLeft className="w-4 h-4" />
            Back to Dashboard
          </Link>
          <h1 className="text-3xl font-bold text-gray-900">Exam Results</h1>
          <p className="text-gray-600 mt-1">
            Completed {exam?.completed_at ? new Date(exam.completed_at).toLocaleDateString() : 'recently'}
          </p>
        </div>
        <div className="sm:ml-auto">
          <button className="btn-secondary" onClick={downloadReport}>
            <Download className="w-4 h-4 mr-2" />
            Download Report
          </button>
        </div>
      </div>

      {/* Overall Score */}
      <div className="card card-soft p-8 text-center">
        <div className="inline-flex items-center justify-center w-32 h-32 rounded-full mb-6"
          style={{
            background: `conic-gradient(${scoreColor(results.overall_score)} ${
              Math.min(results.overall_score, 100)
            }%, rgb(var(--line)) 0)`,
          }}
        >
          <div className="w-24 h-24 rounded-full bg-white flex items-center justify-center flex-col">
            <span className="text-4xl font-bold text-gray-900">{results.overall_score.toFixed(1)}%</span>
            <span className="text-sm text-gray-500">Overall Score</span>
          </div>
        </div>
        <div className="flex items-center justify-center gap-4 mb-6">
          <span className={`px-4 py-2 rounded-full font-semibold ${getScoreColor(results.overall_score)}`}>
            {getMasteryLabel(results.overall_score)}
          </span>
        </div>
        <p className="text-gray-600 max-w-md mx-auto">
          {results.feedback || 'Great effort! Review the topic breakdown below to identify areas for improvement.'}
        </p>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="card p-5">
          <div className="flex items-center gap-3">
            <div className="w-12 h-12 rounded-xl bg-green-100 flex items-center justify-center">
              <CheckCircle className="w-6 h-6 text-green-600" />
            </div>
            <div>
              <p className="text-2xl font-bold text-gray-900">{results.passed_questions}</p>
              <p className="text-sm text-gray-500">Questions Passed</p>
            </div>
          </div>
        </div>
        <div className="card p-5">
          <div className="flex items-center gap-3">
            <div className="w-12 h-12 rounded-xl bg-red-100 flex items-center justify-center">
              <XCircle className="w-6 h-6 text-red-600" />
            </div>
            <div>
              <p className="text-2xl font-bold text-gray-900">{results.total_questions - results.passed_questions}</p>
              <p className="text-sm text-gray-500">Questions Failed</p>
            </div>
          </div>
        </div>
        <div className="card p-5">
          <div className="flex items-center gap-3">
            <div className="w-12 h-12 rounded-xl bg-blue-100 flex items-center justify-center">
              <Clock className="w-6 h-6 text-blue-600" />
            </div>
            <div>
              <p className="text-2xl font-bold text-gray-900">
                {Number(results.time_taken_minutes || 0).toFixed(1)} min
              </p>
              <p className="text-sm text-gray-500">Time Taken</p>
            </div>
          </div>
        </div>
        <div className="card p-5">
          <div className="flex items-center gap-3">
            <div className="w-12 h-12 rounded-xl bg-purple-100 flex items-center justify-center">
              <Award className="w-6 h-6 text-purple-600" />
            </div>
            <div>
              <p className="text-2xl font-bold text-gray-900">{results.total_questions}</p>
              <p className="text-sm text-gray-500">Total Questions</p>
            </div>
          </div>
        </div>
      </div>

      {/* Topic Breakdown */}
      <div className="card p-6">
        <h2 className="text-xl font-semibold text-gray-900 mb-6 flex items-center gap-2">
          <Target className="w-5 h-5 text-primary-600" />
          Topic Performance
        </h2>

        {Object.entries(results.topic_scores).length > 0 ? (
          <div className="space-y-4">
            {Object.entries(results.topic_scores).map(([topic, score]) => (
              <div key={topic} className="p-4 bg-gray-50 rounded-lg">
                <div className="flex items-center justify-between mb-2">
                  <div className="flex items-center gap-3">
                    <span className="font-medium text-gray-900 capitalize">{topic.replace(/-/g, ' ')}</span>
                    <span className={`px-2 py-1 rounded-full text-xs font-medium ${getScoreColor(score)}`}>
                      {score.toFixed(1)}%
                    </span>
                  </div>
                  <span className="text-sm text-gray-500">{getMasteryLabel(score)}</span>
                </div>
                <div className="h-2 bg-gray-200 rounded-full overflow-hidden">
                  <div
                    className="h-full rounded-full transition-all duration-500"
                    style={{
                      width: `${score}%`,
                      backgroundColor: scoreColor(score)
                    }}
                  />
                </div>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-gray-500 text-center py-8">No topic breakdown available</p>
        )}
      </div>

      {/* Strengths & Weaknesses */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card p-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4 flex items-center gap-2">
            <TrendingUp className="w-5 h-5 text-green-600" />
            Strengths
          </h3>
          {results.strengths.length > 0 ? (
            <ul className="space-y-2">
              {results.strengths.map((strength, i) => (
                <li key={i} className="flex items-start gap-2 text-gray-700">
                  <CheckCircle className="w-5 h-5 text-green-500 mt-0.5 flex-shrink-0" />
                  {strength}
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-gray-500">Complete more exams to identify strengths</p>
          )}
        </div>

        <div className="card p-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4 flex items-center gap-2">
            <Brain className="w-5 h-5 text-red-600" />
            Areas for Improvement
          </h3>
          {results.weaknesses.length > 0 ? (
            <ul className="space-y-2">
              {results.weaknesses.map((weakness, i) => (
                <li key={i} className="flex items-start gap-2 text-gray-700">
                  <XCircle className="w-5 h-5 text-red-500 mt-0.5 flex-shrink-0" />
                  {weakness}
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-gray-500">No specific weaknesses identified</p>
          )}
        </div>
      </div>

      {/* Recommendations */}
      {results.recommendations.length > 0 && (
        <div className="card p-6 bg-primary-50 border-primary-100">
          <h3 className="text-lg font-semibold text-gray-900 mb-4 flex items-center gap-2">
            <Trophy className="w-5 h-5 text-primary-600" />
            Recommended Next Steps
          </h3>
          <ol className="space-y-3">
            {results.recommendations.map((rec, i) => (
              <li key={i} className="flex items-start gap-3 text-gray-700">
                <span className="flex-shrink-0 w-6 h-6 rounded-full bg-primary-100 text-primary-700 text-sm font-medium flex items-center justify-center">
                  {i + 1}
                </span>
                <span>{rec}</span>
              </li>
            ))}
          </ol>
        </div>
      )}

      {/* Actions */}
      <div className="flex flex-col sm:flex-row gap-4 justify-center">
        <Link to="/exams" className="btn-secondary px-8">
          <ArrowLeft className="w-4 h-4 mr-2" />
          Back to Exams
        </Link>
        <Link
          to={
            results.weaknesses[0]
              ? `/practice?topic=${encodeURIComponent(results.weaknesses[0])}`
              : '/practice'
          }
          className="btn-primary px-8"
        >
          Practice Weak Areas
          <Target className="w-4 h-4 ml-2" />
        </Link>
        <Link to="/progress" className="btn-outline px-8">
          View Full Progress
        </Link>
      </div>
    </div>
  )
}
