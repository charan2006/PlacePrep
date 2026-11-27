import type { PrepProgram } from '../types'

const formatDate = new Intl.DateTimeFormat(undefined, { day: 'numeric', month: 'short', year: 'numeric' })

export default function ProgramLabel({ program }: { program: PrepProgram }) {
  return <span className="block text-left">
    <span className="block font-semibold">{program.role_title || 'Role unspecified'} · {program.company_name || 'Company unspecified'}</span>
    <time className="block text-xs text-muted mt-0.5" dateTime={program.created_at}>{formatDate.format(new Date(program.created_at))}</time>
  </span>
}
