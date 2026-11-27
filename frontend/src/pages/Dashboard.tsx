import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  BookOpen, Target, Code2, ClipboardCheck, BarChart3,
  Flame, Award, ArrowRight, CheckCircle, Plus
} from 'lucide-react'
import { api } from '../services/api'
import { loadProgramOverview } from '../lib/programOverview'
import ProgramPicker from '../components/ProgramPicker'
import { useAuthStore } from '../stores/authStore'
import { getSelectedProgramId, setSelectedProgramId } from '../lib/selectedProgram'
import type { PrepProgram, PrepModule, ProgressSummary } from '../types'

export default function Dashboard() {
  const { profile } = useAuthStore()
  const [program, setProgram] = useState<PrepProgram | null>(null)
  const [programs, setPrograms] = useState<PrepProgram[]>([])
  const [currentModule, setCurrentModule] = useState<PrepModule | null>(null)
  const [progress, setProgress] = useState<ProgressSummary | null>(null)
  const [loading, setLoading] = useState(true)

  const loadDashboard = useCallback(async (programId?: string | null) => {
    try {
      const selectedId = programId ?? getSelectedProgramId()
      const [{ program: programData, programs: programsData, modules }, progressData] = await Promise.all([
        loadProgramOverview(selectedId),
        api.getProgressSummary(),
      ])
      setPrograms(programsData)
      setProgram(programData)
      setProgress(progressData)

      if (programData) {
        setSelectedProgramId(programData.id)
        const current =
          modules.find((m) => m.status === 'in-progress') ||
          modules.find((m) => m.status !== 'completed' && m.status !== 'locked') ||
          modules.find((m) => m.status === 'locked') ||
          modules[0]
        setCurrentModule(current || null)
      } else {
        setCurrentModule(null)
      }
    } catch (error) {
      console.error('Failed to fetch dashboard data:', error)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadDashboard()
  }, [loadDashboard])

  const handleSelectProgram = (id: string) => {
    setLoading(true)
    setSelectedProgramId(id)
    loadDashboard(id)
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600" />
      </div>
    )
  }

  if (!program) {
    return (
      <div className="max-w-3xl mx-auto text-center py-16">
        <div className="w-20 h-20 rounded-full bg-primary-100 flex items-center justify-center mx-auto mb-6">
          <Target className="w-10 h-10 text-primary-600" />
        </div>
        <h1 className="text-3xl font-bold text-gray-900 mb-4">No Preparation Program Yet</h1>
        <p className="text-gray-600 mb-8 max-w-md mx-auto">
          Get started by creating your personalized interview preparation program based on your target company and role.
        </p>
        <Link to="/onboarding" className="btn-primary inline-flex items-center gap-2 px-8 py-3">
          Create My Program
          <ArrowRight className="w-5 h-5" />
        </Link>
      </div>
    )
  }

  const weekProgress = (program.current_week / program.total_weeks) * 100

  const stats = [
    { label: 'Week', value: `${program.current_week} / ${program.total_weeks}`, icon: BookOpen, color: 'text-blue-600', bg: 'bg-blue-100' },
    { label: 'Questions Solved', value: progress?.total_questions_solved || 0, icon: CheckCircle, color: 'text-green-600', bg: 'bg-green-100' },
    { label: 'Mastery Level', value: progress?.overall_mastery || 'Novice', icon: Award, color: 'text-purple-600', bg: 'bg-purple-100' },
    { label: 'Current Streak', value: `${progress?.streak_days || 0} days`, icon: Flame, color: 'text-orange-600', bg: 'bg-orange-100' },
  ]

  return (
    <div className="space-y-8">
      {/* Program switcher */}
      <ProgramPicker programs={programs} selected={program} onSelect={handleSelectProgram} onRemoved={(remaining, next) => {
        setPrograms(remaining)
        if (next?.id === program.id) return
        setProgram(next)
        setCurrentModule(null)
        if (next) handleSelectProgram(next.id)
      }} />

      {/* Welcome Header */}
      <div className="study-header flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <p className="study-label">Today’s study desk</p>
          <h1 className="text-2xl font-bold text-gray-900">
            Welcome back, {profile?.full_name?.split(' ')[0] || 'there'}!
          </h1>
          <p className="text-gray-600 mt-1">
            {program.current_week === program.total_weeks
              ? 'Final week! You\'re almost there.'
              : `Week ${program.current_week} of ${program.total_weeks} - Keep pushing!`}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link to="/onboarding" className="btn-secondary inline-flex items-center gap-2">
            <Plus className="w-4 h-4" />
            New Program
          </Link>
          <Link
            to="/program"
            className="btn-primary inline-flex items-center gap-2"
          >
            View Full Program
            <ArrowRight className="w-4 h-4" />
          </Link>
        </div>
      </div>

      {/* Progress Bar */}
      <div className="card p-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold text-gray-900">Overall Progress</h2>
          <span className="text-sm font-medium text-gray-600">{Math.round(weekProgress)}% complete</span>
        </div>
        <div className="progress">
          <div
            className="progress-bar"
            style={{ width: `${weekProgress}%` }}
          />
        </div>
        <div className="flex justify-between text-xs text-gray-500 mt-2">
          <span>Week 1</span>
          <span>Week {program.total_weeks}</span>
        </div>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {stats.map((stat) => (
          <div key={stat.label} className="card p-5">
            <div className="flex items-center gap-3">
              <div className={`w-12 h-12 rounded-xl flex items-center justify-center ${stat.bg}`}>
                <stat.icon className={`w-6 h-6 ${stat.color}`} />
              </div>
              <div>
                <p className="text-2xl font-bold text-gray-900">{stat.value}</p>
                <p className="text-sm text-gray-500">{stat.label}</p>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Current Module */}
      {currentModule && (
        <div className="card p-6">
          <div className="flex items-start justify-between mb-4">
            <div>
              <div className="flex items-center gap-2 text-sm mb-1">
                <span
                  className={`badge ${
                    currentModule.status === 'completed'
                      ? 'badge-completed'
                      : currentModule.status === 'locked'
                      ? 'badge-locked'
                      : 'badge-in-progress'
                  }`}
                >
                  {currentModule.status === 'completed'
                    ? 'Completed'
                    : currentModule.status === 'locked'
                    ? 'Locked'
                    : 'In Progress'}
                </span>
                <span className="text-gray-500">Week {currentModule.week_number}</span>
              </div>
              <h2 className="text-xl font-semibold text-gray-900">{currentModule.title}</h2>
              <p className="text-gray-600 mt-1">{currentModule.description}</p>
            </div>
            <Link
              to={`/program/${currentModule.week_number}`}
              className="btn-primary"
            >
              Continue Learning
              <ArrowRight className="w-4 h-4 ml-2" />
            </Link>
          </div>

          <div className="flex flex-wrap gap-2">
            {currentModule.topics.slice(0, 5).map((topic) => (
              <span key={topic} className="badge badge-secondary bg-gray-100 text-gray-700">
                {topic}
              </span>
            ))}
            {currentModule.topics.length > 5 && (
              <span className="badge badge-secondary bg-gray-100 text-gray-700">
                +{currentModule.topics.length - 5} more
              </span>
            )}
          </div>
        </div>
      )}

      {/* Quick Actions */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Link
          to="/practice"
          className="card-hover p-5 flex items-center gap-4 group"
        >
          <div className="w-12 h-12 rounded-xl bg-primary-100 flex items-center justify-center group-hover:bg-primary-200 transition-colors">
            <Code2 className="w-6 h-6 text-primary-600" />
          </div>
          <div>
            <h3 className="font-medium text-gray-900">Practice Problems</h3>
            <p className="text-sm text-gray-500">Solve coding questions</p>
          </div>
        </Link>

        <Link
          to="/exams"
          className="card-hover p-5 flex items-center gap-4 group"
        >
          <div className="w-12 h-12 rounded-xl bg-purple-100 flex items-center justify-center group-hover:bg-purple-200 transition-colors">
            <ClipboardCheck className="w-6 h-6 text-purple-600" />
          </div>
          <div>
            <h3 className="font-medium text-gray-900">Mock Exams</h3>
            <p className="text-sm text-gray-500">Take timed practice exams</p>
          </div>
        </Link>

        <Link
          to="/progress"
          className="card-hover p-5 flex items-center gap-4 group"
        >
          <div className="w-12 h-12 rounded-xl bg-green-100 flex items-center justify-center group-hover:bg-green-200 transition-colors">
            <BarChart3 className="w-6 h-6 text-green-600" />
          </div>
          <div>
            <h3 className="font-medium text-gray-900">Progress Analytics</h3>
            <p className="text-sm text-gray-500">Track your improvement</p>
          </div>
        </Link>

        <Link
          to="/program"
          className="card-hover p-5 flex items-center gap-4 group"
        >
          <div className="w-12 h-12 rounded-xl bg-orange-100 flex items-center justify-center group-hover:bg-orange-200 transition-colors">
            <Target className="w-6 h-6 text-orange-600" />
          </div>
          <div>
            <h3 className="font-medium text-gray-900">Full Program</h3>
            <p className="text-sm text-gray-500">View all weeks & modules</p>
          </div>
        </Link>
      </div>

      {/* Weak Areas */}
      {progress && progress.topics.length > 0 && (
        <div className="card p-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">Focus Areas</h2>
          <p className="text-sm text-gray-600 mb-4">
            These topics need the most attention based on your practice history
          </p>
          <div className="space-y-3">
            {progress.topics
              .filter(t => t.mastery_level === 'novice' || t.mastery_level === 'learning')
              .slice(0, 3)
              .map((topic) => (
                <div key={topic.topic} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                  <div className="flex items-center gap-3">
                    <div className={`w-8 h-8 rounded-lg flex items-center justify-center ${
                      topic.mastery_level === 'novice' ? 'bg-red-100 text-red-600' : 'bg-yellow-100 text-yellow-600'
                    }`}>
                      {topic.mastery_level === 'novice' ? (
                        <span className="text-xs font-bold">!</span>
                      ) : (
                        <span className="text-xs font-bold">~</span>
                      )}
                    </div>
                    <div>
                      <p className="font-medium text-gray-900">{topic.topic}</p>
                      <p className="text-sm text-gray-500">
                        {topic.questions_solved}/{topic.questions_attempted} solved • {topic.mastery_level}
                      </p>
                    </div>
                  </div>
                  <Link
                    to={`/practice?topic=${encodeURIComponent(topic.topic)}`}
                    className="btn-secondary text-sm"
                  >
                    Practice
                  </Link>
                </div>
              ))}
          </div>
        </div>
      )}
    </div>
  )
}
