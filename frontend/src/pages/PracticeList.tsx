import { useEffect, useMemo, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { Code2, Search, SlidersHorizontal, Clock, ArrowRight, BookOpen } from 'lucide-react'
import { api } from '../services/api'
import { getErrorMessage } from '../lib/errors'
import type { Difficulty, Question } from '../types'
import toast from 'react-hot-toast'

const difficultyOptions: Array<{ value: '' | Difficulty; label: string }> = [
  { value: '', label: 'All difficulties' },
  { value: 'easy', label: 'Easy' },
  { value: 'medium', label: 'Medium' },
  { value: 'hard', label: 'Hard' },
]

export default function PracticeList() {
  const [searchParams, setSearchParams] = useSearchParams()
  const [questions, setQuestions] = useState<Question[]>([])
  const [topics, setTopics] = useState<string[]>([])
  const [loading, setLoading] = useState(true)
  const [search, setSearch] = useState('')

  const topic = searchParams.get('topic') || ''
  const difficulty = (searchParams.get('difficulty') || '') as '' | Difficulty

  useEffect(() => {
    const loadTopics = async () => {
      try {
        setTopics(await api.getTopics())
      } catch {
        // Topic filters are optional; the list still works without them.
      }
    }
    void loadTopics()
  }, [])

  useEffect(() => {
    let cancelled = false
    const loadQuestions = async () => {
      setLoading(true)
      try {
        const data = await api.getQuestions({
          topic: topic || undefined,
          difficulty: difficulty || undefined,
          limit: 100,
        })
        if (!cancelled) setQuestions(data)
      } catch (error) {
        if (!cancelled) toast.error(getErrorMessage(error, 'Failed to load questions'))
      } finally {
        if (!cancelled) setLoading(false)
      }
    }
    void loadQuestions()
    return () => {
      cancelled = true
    }
  }, [topic, difficulty])

  const visibleQuestions = useMemo(() => {
    const query = search.trim().toLowerCase()
    if (!query) return questions
    return questions.filter(
      (question) =>
        question.title.toLowerCase().includes(query) ||
        question.topic.toLowerCase().includes(query) ||
        question.tags.some((tag) => tag.toLowerCase().includes(query))
    )
  }, [questions, search])

  const updateFilter = (key: 'topic' | 'difficulty', value: string) => {
    const next = new URLSearchParams(searchParams)
    if (value) next.set(key, value)
    else next.delete(key)
    setSearchParams(next, { replace: true })
  }

  return (
    <div className="space-y-8">
      <div className="study-header flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <p className="study-label">Question library</p>
          <h1 className="text-3xl font-bold text-gray-900">Practice Problems</h1>
          <p className="text-gray-600 mt-1">
            Solve coding problems and get instant feedback on every test case.
          </p>
        </div>
        <Link to="/exams" className="btn-secondary inline-flex items-center gap-2">
          Take a mock exam
          <ArrowRight className="w-4 h-4" />
        </Link>
      </div>

      <div className="card p-4">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
            <input
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              className="input pl-9"
              placeholder="Search by title or tag..."
            />
          </div>
          <div className="relative">
            <SlidersHorizontal className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
            <select
              value={topic}
              onChange={(event) => updateFilter('topic', event.target.value)}
              className="input pl-9"
            >
              <option value="">All topics</option>
              {topics.map((item) => (
                <option key={item} value={item}>
                  {item.replace(/-/g, ' ')}
                </option>
              ))}
            </select>
          </div>
          <select
            value={difficulty}
            onChange={(event) => updateFilter('difficulty', event.target.value)}
            className="input"
          >
            {difficultyOptions.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </div>
      </div>

      {loading ? (
        <div className="flex items-center justify-center h-64">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600" />
        </div>
      ) : visibleQuestions.length === 0 ? (
        <div className="card p-12 text-center">
          <div className="w-14 h-14 rounded-full bg-gray-100 flex items-center justify-center mx-auto mb-4">
            <BookOpen className="w-7 h-7 text-gray-400" />
          </div>
          <h2 className="text-lg font-semibold text-gray-900 mb-2">No questions found</h2>
          <p className="text-gray-600">
            Try clearing the filters or generating a new prep program.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {visibleQuestions.map((question) => (
            <div key={question.id} className="card-hover p-5 flex flex-col gap-4">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2 mb-1">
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
                  <h2 className="text-lg font-semibold text-gray-900">{question.title}</h2>
                </div>
                <div className="w-10 h-10 rounded-lg bg-primary-100 flex items-center justify-center flex-shrink-0">
                  <Code2 className="w-5 h-5 text-primary-600" />
                </div>
              </div>

              <p className="text-sm text-gray-600 line-clamp-2">{question.description}</p>

              <div className="flex flex-wrap items-center gap-3 text-sm text-gray-500 mt-auto">
                <span className="inline-flex items-center gap-1">
                  <Clock className="w-4 h-4" />
                  {question.time_limit_minutes} min
                </span>
                <span>{question.examples.length} examples</span>
                {question.tags.slice(0, 2).map((tag) => (
                  <span key={tag} className="badge bg-gray-100 text-gray-600">
                    {tag}
                  </span>
                ))}
              </div>

              <Link
                to={`/practice/${question.id}`}
                className="btn-primary w-full"
              >
                Solve problem
                <ArrowRight className="w-4 h-4 ml-2" />
              </Link>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
