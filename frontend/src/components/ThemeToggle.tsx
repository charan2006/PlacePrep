import { Moon, Sun } from 'lucide-react'
import { useThemeStore } from '../stores/themeStore'

export default function ThemeToggle({ className = '' }: { className?: string }) {
  const mode = useThemeStore((s) => s.mode)
  const toggle = useThemeStore((s) => s.toggle)
  const isDark = mode === 'dark'

  return (
    <button
      type="button"
      onClick={toggle}
      role="switch"
      aria-label="Dark mode"
      aria-checked={isDark}
      title={isDark ? 'Light mode' : 'Dark mode'}
      className={`theme-toggle ${className}`}
      data-mode={mode}
    >
      <span className="theme-toggle-track">
        <span className={`theme-toggle-thumb ${isDark ? 'is-dark' : ''}`}>
          {isDark ? <Moon className="w-3.5 h-3.5" /> : <Sun className="w-3.5 h-3.5" />}
        </span>
      </span>
    </button>
  )
}
