// Entries belong to one API client/session. Clearing the map also detaches any
// pending entries, so a slow response cannot repopulate an invalidated cache.
export class ReadCache {
  private entries = new Map<string, { promise: Promise<unknown>; expires: number }>()

  constructor(private ttl = 30_000, private limit = 64) {}

  get<T>(key: string, load: () => Promise<T>): Promise<T> {
    const hit = this.entries.get(key)
    if (hit && hit.expires > Date.now()) return hit.promise as Promise<T>

    this.entries.delete(key)
    if (this.entries.size >= this.limit) this.entries.delete(this.entries.keys().next().value!)
    const entry = { promise: load(), expires: Infinity }
    this.entries.set(key, entry)
    entry.promise.then(
      () => { entry.expires = Date.now() + this.ttl },
      () => { if (this.entries.get(key) === entry) this.entries.delete(key) },
    )
    return entry.promise
  }

  clear() { this.entries.clear() }
}
