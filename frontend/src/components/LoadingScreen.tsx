export default function LoadingScreen() {
  return (
    <div className="min-h-screen flex items-center justify-center bg-surface relative overflow-hidden">
      <div className="orbs">
        <div className="orb orb-1" />
        <div className="orb orb-2" />
        <div className="orb orb-3" />
      </div>
      <div className="relative flex flex-col items-center gap-4 animate-fade-up">
        <div className="w-16 h-16 rounded-2xl flex items-center justify-center bg-primary-600">
          <img src="/logo.png" alt="Logo" className="w-8 h-8" />
        </div>
        <div className="flex gap-1.5">
          <span className="w-2 h-2 rounded-full bg-primary-500 animate-bounce [animation-delay:-0.2s]" />
          <span className="w-2 h-2 rounded-full bg-accent animate-bounce [animation-delay:-0.1s]" />
          <span className="w-2 h-2 rounded-full bg-primary-600 animate-bounce" />
        </div>
        <p className="text-sm font-medium text-muted">Loading PlacePrep…</p>
      </div>
    </div>
  )
}
