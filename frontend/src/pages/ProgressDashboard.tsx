import { useEffect, useState } from 'react'
import type { CSSProperties } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../services/api'
import { getErrorMessage } from '../lib/errors'
import { downloadCsv } from '../lib/download'
import type { ProgressSummary } from '../types'

const days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
const weeklyGoal = 30

function mondayKey(weeksAgo: number) {
  const d = new Date()
  d.setUTCDate(d.getUTCDate() - (d.getUTCDay() + 6) % 7 - weeksAgo * 7)
  return d.toISOString().slice(0, 10)
}

function WeeklyReview({ progress }: { progress: ProgressSummary }) {
  const [period, setPeriod] = useState('current')
  const week = progress.weekly_activity.find(w => w.week_start === mondayKey(period === 'current' ? 0 : 1))
  const solved = week?.questions_solved ?? 0
  const attempted = week?.questions_attempted ?? 0
  const minutes = Math.round((week?.time_seconds ?? 0) / 60)
  const counts = week?.daily_solved ?? days.map(() => 0)
  const peak = Math.max(...counts)
  const percent = `${Math.min(100, Math.round(100 * solved / weeklyGoal))}%`
  const stats = [
    ['Problems solved', solved],
    ['Solve rate', `${attempted ? Math.round(100 * solved / attempted) : 0}%`],
    ['Focused practice', `${Math.floor(minutes / 60)}h ${minutes % 60}m`],
  ] as const

  return <section aria-labelledby="week-title" className="space-y-4 animate-fade-up delay-1">
    <div className="flex flex-wrap items-center justify-between gap-3">
      <h2 id="week-title" className="text-2xl font-bold">Weekly review</h2>
      <label className="flex items-center gap-3 text-muted">Study period
        <select className="select w-auto" value={period} onChange={e => setPeriod(e.target.value)}>
          <option value="current">This week</option><option value="previous">Last week</option>
        </select>
      </label>
    </div>
    <div className="grid gap-5 sm:grid-cols-3">{stats.map(([label, value], i) => <div key={label} className="card-hover p-5">
      <div className={`stat-value${i === 0 ? ' text-primary-700' : ''}`}>{value}</div><div className="stat-label">{label}</div>
    </div>)}</div>
    <div className="grid gap-5 lg:grid-cols-[1.4fr_1fr]">
      <section className="card p-5">
        <p className="study-label">Practice rhythm</p><h3 className="text-lg font-bold">Problems solved per day</h3>
        <ol className="my-4 grid grid-cols-7 gap-2" aria-label="Daily solved counts, Monday to Sunday (UTC)">{days.map((day, i) => <li key={day} className="flex h-40 flex-col items-center justify-end gap-1 text-sm">
          <strong>{counts[i]}</strong><span className={`w-full max-w-11 rounded-t-lg motion-safe:transition-[height] ${peak && counts[i] === peak ? 'bg-primary-600' : 'bg-primary-300'}`}
            style={{ height: `${6.6 * counts[i] / Math.max(6, peak)}rem` }} /><span>{day}</span>
        </li>)}</ol>
        <p className="text-sm text-muted" aria-live="polite">{period === 'current' ? 'This week' : 'Last week'}: {solved} solved.
          {peak > 0 && ` Best day: ${days[counts.indexOf(peak)]}, with ${peak} solved.`}</p>
      </section>
      <section className="card p-5">
        <p className="study-label">Weekly target</p><h3 className="text-lg font-bold">Solve {weeklyGoal} problems</h3>
        <div className="flex items-center gap-4 my-6">
          <div className="score-ring w-24 h-24 shrink-0" style={{ '--pct': percent } as CSSProperties}><strong className="ring-inner w-[4.75rem] h-[4.75rem] text-xl">{percent}</strong></div>
          <p className="text-muted">{solved >= weeklyGoal ? 'Weekly goal reached!' : `${weeklyGoal - solved} more to reach the weekly goal.`}</p>
        </div>
        <Link to="/practice" className="btn btn-primary">Continue practicing →</Link>
      </section>
    </div>
  </section>
}

function TopicBreakdown({ topics }: { topics: ProgressSummary['topics'] }) {
  const ordered = [...topics].sort((a, b) => a.mastery_percentage - b.mastery_percentage)
  function exportReport() {
    downloadCsv(`placeprep-progress-${new Date().toISOString().slice(0, 10)}.csv`, [
      ['Topic', 'Attempted', 'Solved', 'Mastery %', 'Mastery level', 'Avg time (s)', 'Last practiced'],
      ...ordered.map(t => [t.topic, t.questions_attempted, t.questions_solved, t.mastery_percentage.toFixed(1),
        t.mastery_level, t.avg_time_seconds, t.last_practiced ?? 'Never']),
    ])
  }
  return <section className="card p-5 animate-fade-up delay-2" aria-labelledby="mastery-title">
    <p className="study-label">All-time mastery</p><h2 className="text-2xl font-bold" id="mastery-title">Topic breakdown</h2>
    <p className="my-2 text-sm text-muted">{topics.length ? 'Open a topic for your next practice step.' : 'Practice a question to start tracking topic mastery.'}</p>
    {ordered.map((t, i) => <details className="border-t border-line py-3" key={`${t.topic}:${t.subtopic ?? ''}`} open={i === 0}>
      <summary className="cursor-pointer font-semibold">{t.topic.replace(/-/g, ' ')}{t.subtopic && ` · ${t.subtopic}`} <strong className="float-right">{Math.round(t.mastery_percentage)}%</strong></summary>
      <div className="progress mt-3"><div className="progress-bar" style={{ width: `${Math.min(100, t.mastery_percentage)}%` }} /></div>
      <p className="my-2 text-muted">{t.questions_solved} of {t.questions_attempted} solved · {t.mastery_level}</p>
      <Link className="btn btn-secondary btn-sm" to={`/practice?topic=${encodeURIComponent(t.topic)}`}>Practice this topic →</Link>
    </details>)}
    {topics.length > 0 && <button className="btn btn-ghost btn-sm" onClick={exportReport}>Export report (CSV)</button>}
  </section>
}

export default function ProgressDashboard() {
  const [progress, setProgress] = useState<ProgressSummary | null>(null)
  const [error, setError] = useState('')
  const [attempt, setAttempt] = useState(0)
  useEffect(() => {
    let active = true
    setError('')
    api.getProgressSummary().then(
      result => { if (active) setProgress(result) },
      e => { if (active) setError(getErrorMessage(e, 'Failed to load progress')) },
    )
    return () => { active = false }
  }, [attempt])

  return <div className="space-y-6 text-ink">
    <header className="study-header flex flex-wrap items-center justify-between gap-4 animate-fade-up">
      <div><p className="study-label">Study journal</p><h1 className="text-3xl font-bold">Your progress</h1>
        <p className="mt-1 text-muted">See where your practice paid off and what to study next.</p></div>
      {progress && <span className="badge-medium">🔥 {progress.streak_days}-day streak</span>}
    </header>
    {error ? <section className="card p-5 space-y-3"><p role="alert" className="text-danger">{error}</p><button className="btn btn-secondary" onClick={() => setAttempt(n => n + 1)}>Retry</button></section>
      : progress ? <><WeeklyReview progress={progress} /><TopicBreakdown topics={progress.topics} /></>
      : <p role="status" className="text-muted">Loading your progress…</p>}
  </div>
}
