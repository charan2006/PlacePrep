export function getErrorMessage(error: unknown, fallback = 'Something went wrong'): string {
  if (typeof error === 'string') return error
  if (!error || typeof error !== 'object') return fallback

  const maybe = error as {
    message?: string
    response?: { data?: { detail?: unknown } }
  }
  const detail = maybe.response?.data?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    const first = detail[0] as { msg?: string } | undefined
    if (first?.msg) return first.msg
  }
  if (maybe.message && maybe.message !== 'Network Error') return maybe.message
  if (maybe.message === 'Network Error') {
    return 'Cannot reach the server. Make sure the backend is running.'
  }
  return fallback
}
