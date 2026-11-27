import { api } from '../services/api'
import type { PrepProgram } from '../types'

export function selectProgram(programs: PrepProgram[], selectedId: string | null) {
  return programs.find(p => p.id === selectedId)
    ?? programs.find(p => p.status === 'active') ?? programs[0] ?? null
}

export async function loadProgramOverview(selectedId: string | null) {
  // The list contains full program records, newest first. Don't fetch the
  // same record again just to find the selected (or newest active) plan.
  const programs = await api.listPrograms()
  const program = selectProgram(programs, selectedId)
  const modules = program ? await api.getProgramModules(program.id) : []
  return { programs, program, modules }
}
