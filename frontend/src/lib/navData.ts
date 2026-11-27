import { api } from '../services/api'
import { getSelectedProgramId } from './selectedProgram'
import { loadProgramOverview } from './programOverview'
import type { navPages } from './navPages'

// Start reads on link activation, alongside the lazy import. Hovering only
// warms code; it mustn't generate API traffic. Pages join these cached reads.
export function startNavReads(path: keyof typeof navPages) {
  const overview = () => loadProgramOverview(getSelectedProgramId())
  switch (path) {
    case '/dashboard': return Promise.all([overview(), api.getProgressSummary()])
    case '/program': return overview()
    case '/progress': return api.getProgressSummary()
    case '/exams': return api.getExams()
    case '/practice': return Promise.all([api.getQuestions({ limit: 100 }), api.getTopics()])
    case '/admin':
    case '/settings': return Promise.resolve()
  }
}
