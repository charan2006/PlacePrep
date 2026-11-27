import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  BookOpen, CheckCircle, Lock, Clock, Target,
  ArrowRight, ChevronDown, ChevronUp, Plus
} from 'lucide-react'
import { loadProgramOverview } from '../lib/programOverview'
import ProgramPicker from '../components/ProgramPicker'
import { getSelectedProgramId, setSelectedProgramId } from '../lib/selectedProgram'
import type { PrepProgram, PrepModule } from '../types'

export default function PrepProgram() {
  const [program, setProgram] = useState<PrepProgram | null>(null)
  const [programs, setPrograms] = useState<PrepProgram[]>([])
  const [modules, setModules] = useState<PrepModule[]>([])
  const [loading, setLoading] = useState(true)
  const [expandedWeek, setExpandedWeek] = useState<number | null>(null)

  const loadProgram = useCallback(async (programId?: string | null) => {
    setLoading(true)
    try {
      const selectedId = programId ?? getSelectedProgramId()
      const { program: programData, programs: programsData, modules: modulesData } = await loadProgramOverview(selectedId)
      setPrograms(programsData)
      setProgram(programData)
      if (programData) {
        setSelectedProgramId(programData.id)
        setModules(modulesData)
      } else {
        setModules([])
      }
    } catch (error) {
      console.error('Failed to fetch program:', error)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadProgram()
  }, [loadProgram])

  const handleSelectProgram = (id: string) => {
    setSelectedProgramId(id)
    loadProgram(id)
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
        <h1 className="text-3xl font-bold text-gray-900 mb-4">No Preparation Program</h1>
        <p className="text-gray-600 mb-8 max-w-md mx-auto">
          You haven't created a preparation program yet. Complete the onboarding to generate your personalized plan.
        </p>
        <Link to="/onboarding" className="btn-primary inline-flex items-center gap-2 px-8 py-3">
          Create My Program
          <ArrowRight className="w-5 h-5" />
        </Link>
      </div>
    )
  }

  const completedWeeks = modules.filter(m => m.status === 'completed').length

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="study-header flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
        <div>
          <p className="study-label">Weekly roadmap</p>
          <h1 className="text-3xl font-bold text-gray-900">Your Preparation Program</h1>
          <p className="text-gray-600 mt-2">
            {program.total_weeks}-week plan for{' '}
            {[program.company_name, program.role_title].filter(Boolean).join(' · ') || 'your target company'}
          </p>
        </div>
        <Link to="/onboarding" className="btn-secondary inline-flex items-center gap-2">
          <Plus className="w-4 h-4" />
          New Program
        </Link>
      </div>

      {/* Program switcher */}
      <ProgramPicker programs={programs} selected={program} onSelect={handleSelectProgram} onRemoved={(remaining, next) => {
        setPrograms(remaining)
        if (next?.id === program.id) return
        setProgram(next)
        setModules([])
        setExpandedWeek(null)
        if (next) void loadProgram(next.id)
      }} />

      {/* Program Overview */}
      <div className="card p-6">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="text-center">
            <p className="text-3xl font-bold text-primary-600">{completedWeeks} / {program.total_weeks}</p>
            <p className="text-gray-600 mt-1">Weeks Completed</p>
          </div>
          <div className="text-center border-x border-gray-200 my-4 md:my-0">
            <p className="text-3xl font-bold text-gray-900">{program.current_week}</p>
            <p className="text-gray-600 mt-1">Current Week</p>
          </div>
          <div className="text-center">
            <p className="text-3xl font-bold text-green-600">
              {modules.filter(m => m.status !== 'locked').length} / {program.total_weeks}
            </p>
            <p className="text-gray-600 mt-1">Weeks Unlocked</p>
          </div>
        </div>
      </div>

      {/* Week Timeline */}
      <div className="space-y-4 border-l-2 border-primary-200 pl-3 sm:pl-5">
        {modules.map((module) => {
          const isCurrent = module.status === 'in-progress'
          const isCompleted = module.status === 'completed'
          const isLocked = module.status === 'locked'
          const canAccess = !isLocked

          return (
            <div
              key={module.id}
              className={`card overflow-hidden transition-all ${
                isCurrent ? 'ring-2 ring-primary-500' : ''
              }`}
            >
              <div className="p-5">
                <div className="flex items-center gap-4">
                  {/* Week indicator */}
                  <div
                    className={`flex-shrink-0 w-16 h-16 rounded-xl flex items-center justify-center flex-col ${
                      isCompleted
                        ? 'bg-green-100 text-green-600'
                        : isCurrent
                        ? 'bg-primary-100 text-primary-600'
                        : 'bg-gray-100 text-gray-400'
                    }`}
                  >
                    {isCompleted ? (
                      <CheckCircle className="w-8 h-8" />
                    ) : isLocked ? (
                      <Lock className="w-8 h-8" />
                    ) : (
                      <>
                        <span className="text-lg font-bold">W{module.week_number}</span>
                        <span className="text-xs text-gray-500">{isCurrent ? 'Current' : 'Ready'}</span>
                      </>
                    )}
                  </div>

                  {/* Week content */}
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-3 mb-2">
                      <h3 className="text-lg font-semibold text-gray-900">
                        {module.title}
                      </h3>
                      {isCurrent && (
                        <span className="badge badge-in-progress">In Progress</span>
                      )}
                      {isCompleted && (
                        <span className="badge badge-completed">Completed</span>
                      )}
                      {isLocked && (
                        <span className="badge badge-locked">Locked</span>
                      )}
                    </div>
                    <p className="text-gray-600 mb-2">{module.description}</p>
                    <div className="flex flex-wrap gap-2">
                      {module.topics.slice(0, 4).map((topic) => (
                        <span key={topic} className="badge bg-gray-100 text-gray-700">
                          {topic}
                        </span>
                      ))}
                      {module.topics.length > 4 && (
                        <span className="badge bg-gray-100 text-gray-700">
                          +{module.topics.length - 4} more
                        </span>
                      )}
                    </div>
                  </div>

                  {/* Meta */}
                  <div className="flex items-center gap-6 text-sm text-gray-500">
                    <div className="flex items-center gap-1">
                      <Clock className="w-4 h-4" />
                      <span>{module.estimated_hours}h</span>
                    </div>
                    <div className="flex items-center gap-1">
                      <BookOpen className="w-4 h-4" />
                      <span>{module.learning_objectives.length} objectives</span>
                    </div>
                  </div>

                  {/* Action */}
                  <div className="ml-auto flex items-center gap-3">
                    {canAccess && (
                      <Link
                        to={`/program/${module.week_number}`}
                        className="btn-primary"
                      >
                        {isCompleted ? 'Review' : isCurrent ? 'Continue' : 'Start'}
                        <ArrowRight className="w-4 h-4 ml-2" />
                      </Link>
                    )}
                    <button
                      onClick={() => setExpandedWeek(expandedWeek === module.week_number ? null : module.week_number)}
                      className="p-2 rounded-lg hover:bg-gray-100 text-gray-500 hover:text-gray-700"
                    >
                      {expandedWeek === module.week_number ? (
                        <ChevronUp className="w-5 h-5" />
                      ) : (
                        <ChevronDown className="w-5 h-5" />
                      )}
                    </button>
                  </div>
                </div>
              </div>

              {/* Expanded details */}
              {expandedWeek === module.week_number && (
                <div className="bg-gray-50 border-t border-gray-200 p-5">
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <div>
                      <h4 className="font-medium text-gray-900 mb-3">Learning Objectives</h4>
                      <ul className="space-y-2">
                        {module.learning_objectives.map((obj, i) => (
                          <li key={i} className="flex items-start gap-2 text-sm text-gray-600">
                            <CheckCircle className="w-4 h-4 text-green-500 mt-0.5 flex-shrink-0" />
                            {obj}
                          </li>
                        ))}
                      </ul>
                    </div>
                    <div>
                      <h4 className="font-medium text-gray-900 mb-3">All Topics</h4>
                      <div className="flex flex-wrap gap-2">
                        {module.topics.map((topic) => (
                          <span key={topic} className="badge bg-white text-gray-700 border border-gray-200">
                            {topic}
                          </span>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>
              )}
            </div>
          )
        })}
      </div>

      {/* Progress Legend */}
      <div className="card p-4">
        <h4 className="font-medium text-gray-900 mb-3">Legend</h4>
        <div className="flex flex-wrap gap-6 text-sm">
          <div className="flex items-center gap-2">
            <div className="w-4 h-4 rounded bg-green-100" />
            <span className="text-gray-600">Completed</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-4 h-4 rounded bg-primary-100 ring-2 ring-primary-500" />
            <span className="text-gray-600">Current Week</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-4 h-4 rounded bg-gray-100" />
            <span className="text-gray-600">Locked</span>
          </div>
        </div>
      </div>
    </div>
  )
}
