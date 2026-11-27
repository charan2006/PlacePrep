const STORAGE_KEY = 'placeprep.selected_program_id'

export function getSelectedProgramId(): string | null {
  try {
    return localStorage.getItem(STORAGE_KEY)
  } catch {
    return null
  }
}

export function setSelectedProgramId(id: string | null): void {
  try {
    if (id) {
      localStorage.setItem(STORAGE_KEY, id)
    } else {
      localStorage.removeItem(STORAGE_KEY)
    }
  } catch {
    // ignore storage failures
  }
}

export function clearSelectedProgramId(): void {
  setSelectedProgramId(null)
}
