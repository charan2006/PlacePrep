import { create } from 'zustand'

export type ThemeMode = 'light' | 'dark'

const STORAGE_KEY = 'placeprep-theme-mode'

function readMode(): ThemeMode {
  try {
    const saved = localStorage.getItem(STORAGE_KEY)
    if (saved === 'light' || saved === 'dark') return saved
  } catch {
    /* ignore */
  }
  if (window.matchMedia?.('(prefers-color-scheme: dark)').matches) return 'dark'
  return 'light'
}

function applyMode(mode: ThemeMode) {
  const root = document.documentElement
  root.classList.toggle('dark', mode === 'dark')
  root.setAttribute('data-theme', 'sunrise')
  root.setAttribute('data-mode', mode)
}

// Apply ASAP before React paints
const initialMode = readMode()
applyMode(initialMode)

interface ThemeState {
  mode: ThemeMode
  toggle: () => void
  setMode: (mode: ThemeMode) => void
}

export const useThemeStore = create<ThemeState>((set, get) => ({
  mode: initialMode,
  toggle: () => get().setMode(get().mode === 'light' ? 'dark' : 'light'),
  setMode: (mode) => {
    try { localStorage.setItem(STORAGE_KEY, mode) } catch { /* Storage may be unavailable. */ }
    applyMode(mode)
    set({ mode })
  },
}))
