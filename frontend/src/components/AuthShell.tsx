import type { ReactNode } from 'react'
import { Sunrise } from 'lucide-react'
import ThemeToggle from './ThemeToggle'

export default function AuthShell({ title, note, children }: { title: string; note: string; children: ReactNode }) {
  return (
    <main className="min-h-screen grid lg:grid-cols-[minmax(18rem,0.85fr)_1.15fr]">
      <aside className="sunrise-aside hidden lg:flex flex-col justify-center px-12 xl:px-20">
        <Sunrise aria-hidden="true" className="w-14 h-14 mb-6" />
        <p className="text-xs font-bold uppercase tracking-[.18em]">PlacePrep · Study studio</p>
        <h2 className="text-4xl font-bold tracking-tight mt-4 max-w-sm">{title}</h2>
        <p className="mt-4 max-w-sm">{note}</p>
      </aside>
      <section className="flex flex-col px-4 sm:px-8 pb-8">
        <div className="flex justify-end py-4"><ThemeToggle /></div>
        <div className="flex flex-1 justify-center items-center animate-fade-in">{children}</div>
      </section>
    </main>
  )
}
