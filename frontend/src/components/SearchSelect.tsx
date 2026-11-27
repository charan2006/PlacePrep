import { useCallback, useEffect, useId, useRef, useState } from 'react'
import { Building2, Loader2, Search } from 'lucide-react'

export interface SearchSelectOption {
  id: string
  label: string
  hint?: string
}

interface SearchSelectProps {
  label: string
  value: string
  valueLabel: string
  placeholder: string
  onChange: (option: SearchSelectOption | null) => void
  onQueryChange?: (query: string) => void
  fetchSuggestions: (query: string) => Promise<SearchSelectOption[]>
  disabled?: boolean
  required?: boolean
  error?: string
  loading?: boolean
  icon?: typeof Building2
}

export function SearchSelect({
  label,
  value,
  valueLabel,
  placeholder,
  onChange,
  onQueryChange,
  fetchSuggestions,
  disabled = false,
  required = false,
  error,
  loading = false,
  icon: Icon = Search,
}: SearchSelectProps) {
  const id = useId()
  const [query, setQuery] = useState(valueLabel || '')
  const [open, setOpen] = useState(false)
  const [options, setOptions] = useState<SearchSelectOption[]>([])
  const [searching, setSearching] = useState(false)
  const [activeIndex, setActiveIndex] = useState(-1)
  const wrapRef = useRef<HTMLDivElement>(null)
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const skipNextFetch = useRef(false)

  useEffect(() => {
    if (!value && !valueLabel) {
      setQuery('')
      return
    }
    // Keep the selected label visible without re-triggering searches
    skipNextFetch.current = true
    setQuery(valueLabel || '')
  }, [value, valueLabel])

  useEffect(() => {
    const onClickOutside = (event: MouseEvent) => {
      if (wrapRef.current && !wrapRef.current.contains(event.target as Node)) {
        setOpen(false)
      }
    }
    document.addEventListener('mousedown', onClickOutside)
    return () => document.removeEventListener('mousedown', onClickOutside)
  }, [])

  const runSearch = useCallback(
    async (q: string) => {
      if (skipNextFetch.current) {
        skipNextFetch.current = false
        return
      }
      if (!open) return
      setSearching(true)
      try {
        const results = await fetchSuggestions(q)
        setOptions(results)
        setActiveIndex(-1)
      } catch {
        setOptions([])
      } finally {
        setSearching(false)
      }
    },
    [fetchSuggestions, open]
  )

  useEffect(() => {
    if (!open) return
    if (timerRef.current) clearTimeout(timerRef.current)
    timerRef.current = setTimeout(() => {
      void runSearch(query)
    }, 350)
    return () => {
      if (timerRef.current) clearTimeout(timerRef.current)
    }
  }, [query, open, runSearch])

  const handleInput = (next: string) => {
    skipNextFetch.current = false
    setQuery(next)
    setOpen(true)
    onQueryChange?.(next)
    // Clear selection when user edits the text
    if (value && next !== valueLabel) {
      onChange(null)
    }
  }

  const selectOption = (option: SearchSelectOption) => {
    skipNextFetch.current = true
    setQuery(option.label)
    setOpen(false)
    setOptions([])
    onChange(option)
  }

  const handleKeyDown = (event: React.KeyboardEvent<HTMLInputElement>) => {
    if (!open || options.length === 0) {
      if (event.key === 'Enter' && query.trim()) {
        event.preventDefault()
        // Allow free-text: synthesize an option from the typed value
        onChange({
          id: `custom:${query.trim()}`,
          label: query.trim(),
        })
        setOpen(false)
      }
      return
    }
    if (event.key === 'ArrowDown') {
      event.preventDefault()
      setActiveIndex((i) => Math.min(i + 1, options.length - 1))
    } else if (event.key === 'ArrowUp') {
      event.preventDefault()
      setActiveIndex((i) => Math.max(i - 1, 0))
    } else if (event.key === 'Enter') {
      event.preventDefault()
      const option = options[activeIndex] ?? options[0]
      if (option) selectOption(option)
    } else if (event.key === 'Escape') {
      setOpen(false)
    }
  }

  return (
    <div className="relative" ref={wrapRef}>
      <label htmlFor={id} className="label">
        {label} {required && <span className="text-red-500">*</span>}
      </label>
      <div className="relative">
        <Icon className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400 pointer-events-none" />
        <input
          id={id}
          type="text"
          className="input pl-9"
          role="combobox"
          aria-expanded={open}
          aria-controls={`${id}-listbox`}
          aria-autocomplete="list"
          autoComplete="off"
          placeholder={placeholder}
          value={query}
          disabled={disabled}
          onChange={(e) => handleInput(e.target.value)}
          onFocus={() => setOpen(true)}
          onKeyDown={handleKeyDown}
        />
        {(searching || loading) && (
          <Loader2 className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400 animate-spin" />
        )}
      </div>

      {open && (options.length > 0 || searching) && (
        <ul
          id={`${id}-listbox`}
          role="listbox"
          className="absolute z-20 mt-1 max-h-56 w-full overflow-auto rounded-lg border border-gray-200 bg-white shadow-lg"
        >
          {options.map((option, index) => (
            <li
              key={option.id}
              role="option"
              aria-selected={index === activeIndex}
              className={`cursor-pointer px-3 py-2 text-sm ${
                index === activeIndex ? 'bg-primary-50 text-primary-700' : 'text-gray-700'
              } hover:bg-primary-50`}
              onMouseEnter={() => setActiveIndex(index)}
              onMouseDown={(e) => {
                e.preventDefault()
                selectOption(option)
              }}
            >
              <span className="block font-medium">{option.label}</span>
              {option.hint && (
                <span className="block text-xs text-gray-500">{option.hint}</span>
              )}
            </li>
          ))}
        </ul>
      )}

      {open && !searching && options.length === 0 && query.trim().length >= 2 && (
        <div className="absolute z-20 mt-1 w-full rounded-lg border border-gray-200 bg-white px-3 py-2 text-sm text-gray-500 shadow-lg">
          Press Enter to use &quot;{query.trim()}&quot;
        </div>
      )}

      {error && <p className="mt-1 text-sm text-red-600">{error}</p>}
    </div>
  )
}
