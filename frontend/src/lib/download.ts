function triggerDownload(filename: string, contents: string, mime: string) {
  const blob = new Blob([contents], { type: mime })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(url)
}

export function downloadJson(filename: string, data: unknown) {
  triggerDownload(filename, JSON.stringify(data, null, 2), 'application/json')
}

export function downloadCsv(
  filename: string,
  rows: Array<Array<string | number | null | undefined>>
) {
  const escape = (value: string | number | null | undefined) => {
    const text = value === null || value === undefined ? '' : String(value)
    return /[",\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text
  }
  const csv = rows.map((row) => row.map(escape).join(',')).join('\n')
  triggerDownload(filename, csv, 'text/csv;charset=utf-8')
}
