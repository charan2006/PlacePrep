import { useEffect, useRef, useState } from 'react'
import { Layers, Trash2 } from 'lucide-react'
import toast from 'react-hot-toast'
import { api } from '../services/api'
import { getErrorMessage } from '../lib/errors'
import { selectProgram } from '../lib/programOverview'
import { setSelectedProgramId } from '../lib/selectedProgram'
import type { PrepProgram } from '../types'
import ProgramLabel from './ProgramLabel'

interface Props {
  programs: PrepProgram[]
  selected: PrepProgram
  onSelect: (id: string) => void
  onRemoved: (remaining: PrepProgram[], next: PrepProgram | null) => void
}

export default function ProgramPicker({ programs, selected, onSelect, onRemoved }: Props) {
  const [target, setTarget] = useState<PrepProgram | null>(null)
  const [deleting, setDeleting] = useState(false)
  const [error, setError] = useState('')
  const dialog = useRef<HTMLDialogElement>(null)

  useEffect(() => {
    if (target) dialog.current?.showModal()
  }, [target])

  function dismiss() {
    dialog.current?.close()
    setTarget(null)
    setError('')
  }

  async function confirmDelete() {
    if (!target || deleting) return
    setDeleting(true)
    setError('')
    try {
      await api.deleteProgram(target.id)
    } catch (err) {
      setError(getErrorMessage(err, 'Could not delete this program. Please try again.'))
      setDeleting(false)
      return
    }
    const remaining = programs.filter(p => p.id !== target.id)
    const next = selectProgram(remaining, selected.id)
    setSelectedProgramId(next?.id ?? null)
    dismiss()
    setDeleting(false)
    onRemoved(remaining, next)
    toast.success('Program deleted')
  }

  return <section className="card p-4" aria-label="Your programs">
    <h2 className="flex items-center gap-2 mb-3 text-sm font-semibold"><Layers className="w-4 h-4 text-muted" />Your programs</h2>
    <div className="flex flex-wrap gap-2">{programs.map(p => {
      const active = p.id === selected.id
      return <div key={p.id} className={`inline-flex max-w-full items-stretch rounded-lg border ${active ? 'border-primary-500 bg-primary-50 text-primary-700' : 'border-line bg-elevated text-muted'}`}>
        <button type="button" aria-pressed={active} onClick={() => onSelect(p.id)} className="px-3 py-2 text-sm rounded-l-lg hover:bg-soft">
          <ProgramLabel program={p} />
        </button>
        <button type="button" onClick={() => setTarget(p)} title="Delete program"
          aria-label={`Delete ${p.role_title || 'program'} · ${p.company_name || 'Company unspecified'} · ${new Date(p.created_at).toLocaleDateString()}`}
          className="px-3 rounded-r-lg border-l border-line text-muted hover:text-danger hover:bg-soft">
          <Trash2 className="w-4 h-4" />
        </button>
      </div>
    })}</div>
    <dialog ref={dialog} aria-labelledby="delete-program-title" aria-describedby="delete-program-note"
      onCancel={event => { event.preventDefault(); if (!deleting) dismiss() }}
      className="m-auto w-[min(26rem,92vw)] rounded-2xl border border-line p-6 bg-elevated text-ink shadow-lift backdrop:bg-black/50">
      {target && <>
        <h2 id="delete-program-title" className="text-xl font-bold">Delete this program?</h2>
        <div className="my-3 rounded-xl bg-soft p-3"><ProgramLabel program={target} /></div>
        <p id="delete-program-note" className="text-sm text-muted">This permanently removes the program and its weekly modules. Your practice history and mock exams will be kept.</p>
        {error && <p role="alert" className="mt-3 text-sm text-danger">{error}</p>}
        <div className="flex justify-end gap-2 mt-5">
          <button className="btn-secondary" type="button" autoFocus disabled={deleting} onClick={dismiss}>Cancel</button>
          <button className="btn-danger" type="button" disabled={deleting} onClick={confirmDelete}>{deleting ? 'Deleting…' : 'Delete program'}</button>
        </div>
      </>}
    </dialog>
  </section>
}
