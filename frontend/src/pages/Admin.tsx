import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import toast from 'react-hot-toast'
import { api } from '../services/api'
import { getErrorMessage } from '../lib/errors'
import { SearchSelect, type SearchSelectOption } from '../components/SearchSelect'
import ProgramLabel from '../components/ProgramLabel'
import type { AdminUserReport, DirectoryUser, Role } from '../types'

const PAGE_SIZE = 25

function AddUser({ onAdded, onCancel }: { onAdded: (user: DirectoryUser) => void; onCancel: () => void }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const fields = new FormData(event.currentTarget)
    setBusy(true); setError('')
    try {
      const user = await api.adminAddUser({ email: String(fields.get('email')).trim(),
        full_name: String(fields.get('name')).trim(), password: String(fields.get('password')) })
      onAdded(user)
    } catch (e) { setError(getErrorMessage(e)); setBusy(false) }
  }
  return <form className="card p-5 space-y-4" onSubmit={submit}>
    <h2 className="text-xl font-bold">Add a user</h2>
    <p className="text-sm text-muted">Creates a learner account ready to sign in. Share the initial password privately with the learner.</p>
    <fieldset disabled={busy} className="grid sm:grid-cols-3 gap-3">
      <label className="label">Full name<input className="input" name="name" required maxLength={150} /></label>
      <label className="label">Email<input className="input" name="email" type="email" required /></label>
      <label className="label">Initial password<input className="input" autoComplete="new-password" name="password" type="password" minLength={8} maxLength={128} required /></label>
    </fieldset>
    {error && <p role="alert" className="text-danger">{error}</p>}
    <div className="flex gap-2"><button className="btn-primary" disabled={busy}>{busy ? 'Creating…' : 'Create account'}</button>
      <button className="btn-secondary" type="button" disabled={busy} onClick={onCancel}>Cancel</button></div>
  </form>
}

async function companyOptions(q: string) {
  return (await api.searchCompanies(q)).map(company => ({ id: company.id, label: company.name }))
}

function ProgramForm({ user, onCreated, onCancel }: { user: DirectoryUser; onCreated: () => void; onCancel: () => void }) {
  const [company, setCompany] = useState<SearchSelectOption | null>(null)
  const [roles, setRoles] = useState<Role[]>([])
  const [roleId, setRoleId] = useState('')
  const [weeks, setWeeks] = useState(8)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  useEffect(() => {
    let active = true
    if (company) api.getCompanyRoles(company.id).then(data => {
      if (active) {
        setRoles(data)
        setError(data.length ? '' : 'No roles are available for this company. Choose another company.')
      }
    }, e => { if (active) { setRoles([]); setError(getErrorMessage(e)) } })
    return () => { active = false }
  }, [company])
  async function submit(event: FormEvent) {
    event.preventDefault()
    if (!company || !roleId || busy) return
    setBusy(true); setError('')
    try {
      await api.adminCreateProgram(user.id, { company_id: company.id, role_id: roleId, total_weeks: weeks })
      toast.success('Program created'); onCreated()
    } catch (e) { setError(getErrorMessage(e)); setBusy(false) }
  }
  return <form onSubmit={submit} className="space-y-3 border-t border-line pt-4">
    <p className="font-semibold">New program for {user.email || user.full_name}</p>
    <SearchSelect label="Target company" value={company?.id || ''} valueLabel={company?.label || ''}
      placeholder="Search companies" fetchSuggestions={companyOptions} disabled={busy} onChange={option => {
        const custom = option?.id.startsWith('custom:'); setCompany(custom ? null : option)
        setRoles([]); setRoleId(''); setError(custom ? 'Choose a company from the results.' : '')
      }} />
    <div className="grid sm:grid-cols-2 gap-3">
      <label className="label">Target role<select className="select" value={roleId} onChange={e => setRoleId(e.target.value)} required disabled={!roles.length || busy}>
        <option value="">Select a role</option>{roles.map(r => <option key={r.id} value={r.id}>{r.title} · {r.level}</option>)}
      </select></label>
      <label className="label">Weeks<input className="input" type="number" min={1} max={16} required value={weeks} disabled={busy} onChange={e => setWeeks(Number(e.target.value))} /></label>
    </div>
    {error && <p className="text-danger" role="alert">{error}</p>}
    <div className="flex gap-2"><button className="btn-primary" disabled={busy || !company || !roleId}>{busy ? 'Generating program…' : 'Generate program'}</button>
      <button className="btn-secondary" type="button" onClick={onCancel} disabled={busy}>Cancel</button></div>
  </form>
}

function UserDetail({ user, onDeleted }: { user: DirectoryUser; onDeleted: () => void }) {
  const [report, setReport] = useState<AdminUserReport | null>(null)
  const [version, setVersion] = useState(0)
  const [error, setError] = useState('')
  const [create, setCreate] = useState(false)
  const [confirm, setConfirm] = useState(false)
  const [typed, setTyped] = useState('')
  const [deleting, setDeleting] = useState(false)
  const [deleteError, setDeleteError] = useState('')
  const identity = user.email || user.id
  useEffect(() => {
    let active = true
    setError(''); setReport(null)
    api.getAdminUserReport(user.id).then(r => { if (active) setReport(r) }, e => { if (active) setError(getErrorMessage(e)) })
    return () => { active = false }
  }, [user.id, version])
  async function remove() {
    if (typed !== identity || deleting) return
    setDeleting(true); setDeleteError('')
    try { await api.adminDeleteUser(user.id); toast.success('Account deleted'); onDeleted() }
    catch (e) { setDeleteError(getErrorMessage(e)); setDeleting(false) }
  }
  const progress = report?.progress
  return <section className="card p-5 space-y-5 min-w-0" aria-label="Selected user">
    <header><p className="study-label">Learner record</p><h2 className="text-2xl font-bold break-words">{user.full_name || identity}</h2>
      <p className="text-muted break-all">{identity}</p><p className="mt-1 text-sm text-muted">Joined {new Date(user.created_at).toLocaleDateString()}{user.is_admin && ' · Administrator'}</p></header>
    {error ? <div role="alert">{error} <button className="btn-secondary" onClick={() => setVersion(v => v + 1)}>Retry</button></div> : !progress ? <p role="status">Loading progress…</p> : <>
      <div className="grid sm:grid-cols-3 gap-2">{[['Solved', `${progress.total_questions_solved} / ${progress.total_questions_attempted}`], ['Mastery', progress.overall_mastery], ['Streak', `${progress.streak_days} days`]].map(([label, value]) =>
        <div className="rounded-xl p-3 bg-soft" key={label}><p className="text-sm text-muted">{label}</p><strong className="capitalize">{value}</strong></div>)}</div>
      <details><summary className="cursor-pointer font-semibold">Topic progress ({progress.topics.length})</summary>
        {!progress.topics.length && <p className="text-muted">No practice recorded yet.</p>}
        {progress.topics.map(t => <div key={`${t.topic}:${t.subtopic}`} className="py-2 border-b border-line flex justify-between gap-3 text-sm"><span>{t.topic}{t.subtopic && ` · ${t.subtopic}`}</span><span>{t.questions_solved}/{t.questions_attempted} solved</span></div>)}
      </details>
      <div className="border-t border-line pt-3"><h3 className="font-semibold">Programs ({report?.programs.length})</h3>
        {!report?.programs.length && <p className="text-sm text-muted">No programs yet.</p>}
        {report?.programs.map(p => <div key={p.id} className="py-2 flex flex-wrap gap-2 justify-between items-center"><ProgramLabel program={p} /><span className="badge-primary">Week {p.current_week} of {p.total_weeks}</span></div>)}
      </div>
    </>}
    {!create && !confirm && <div className="flex flex-wrap gap-2"><button className="btn-primary" onClick={() => setCreate(true)}>Create program</button>
      {!user.is_admin && <button className="btn-secondary text-danger" onClick={() => setConfirm(true)}>Delete user</button>}</div>}
    {create && <ProgramForm user={user} onCancel={() => setCreate(false)} onCreated={() => { setCreate(false); setVersion(v => v + 1) }} />}
    {confirm && <div className="space-y-3 border-t border-line pt-4"><h3 className="font-bold text-danger">Permanently delete this account?</h3>
      <p className="text-sm">This removes the account, programs, progress and exam history. This cannot be undone.</p>
      <label className="label">Type {identity} to confirm<input className="input" value={typed} autoComplete="off" onChange={e => setTyped(e.target.value)} disabled={deleting} /></label>
      {deleteError && <p role="alert" className="text-danger">{deleteError}</p>}
      <div className="flex gap-2"><button className="btn-secondary" disabled={deleting} onClick={() => { setConfirm(false); setTyped(''); setDeleteError('') }}>Cancel</button>
        <button className="btn-danger" disabled={deleting || typed !== identity} onClick={remove}>{deleting ? 'Deleting…' : 'Permanently delete user'}</button></div>
    </div>}
  </section>
}

export default function Admin() {
  const [users, setUsers] = useState<DirectoryUser[]>([])
  const [selected, setSelected] = useState<DirectoryUser | null>(null)
  const [page, setPage] = useState(1)
  const [version, setVersion] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [adding, setAdding] = useState(false)
  useEffect(() => {
    let active = true
    setLoading(true); setError(''); setUsers([])
    api.listAdminUsers(page, PAGE_SIZE).then(list => { if (active) setUsers(list) }, e => { if (active) setError(getErrorMessage(e)) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [page, version])
  function changePage(next: number) { setSelected(null); setPage(next) }
  return <div className="space-y-5">
    <header className="study-header flex flex-wrap items-center justify-between gap-3"><div><p className="study-label">Administration</p>
      <h1 className="text-3xl font-bold">Learner management</h1><p className="text-muted mt-1">Review progress, assign preparation programs, and manage accounts.</p></div>
      {!adding && <button className="btn-primary" onClick={() => setAdding(true)}>Add user</button>}</header>
    {adding && <AddUser onCancel={() => setAdding(false)} onAdded={u => { setAdding(false); setPage(1); setSelected(u); setVersion(v => v + 1); toast.success('Account created') }} />}
    <div className="grid xl:grid-cols-[minmax(16rem,1fr)_minmax(0,1.6fr)] gap-5 items-start">
      <section className="card p-5 space-y-3"><h2 className="text-xl font-bold">User directory</h2>
        {loading ? <p role="status">Loading users…</p> : error ? <div role="alert">{error} <button className="btn-secondary" onClick={() => setVersion(v => v + 1)}>Retry</button></div> : <>
          {!users.length && <p className="text-muted">No users on this page.</p>}
          {users.map(u => <button key={u.id} aria-pressed={u.id === selected?.id} className={`block w-full text-left px-3 py-2 rounded-xl border ${u.id === selected?.id ? 'bg-soft border-primary-500' : 'border-line hover:bg-soft'}`} onClick={() => setSelected(u)}>
            <span className="block font-semibold truncate">{u.full_name || u.email || u.id}</span><span className="block text-sm text-muted truncate">{u.email || u.id}</span></button>)}
        </>}
        <div className="flex justify-between items-center gap-2"><button className="btn-secondary btn-sm" disabled={loading || page === 1} onClick={() => changePage(page - 1)}>Previous</button>
          <span className="text-sm">Page {page}</span><button className="btn-secondary btn-sm" disabled={loading || users.length < PAGE_SIZE} onClick={() => changePage(page + 1)}>Next</button></div>
      </section>
      {selected ? <UserDetail key={selected.id} user={selected} onDeleted={() => { setSelected(null); if (users.length === 1 && page > 1) setPage(page - 1); setVersion(v => v + 1) }} />
        : <div className="card p-8 text-muted">Select a user to view their progress and programs.</div>}
    </div>
  </div>
}
