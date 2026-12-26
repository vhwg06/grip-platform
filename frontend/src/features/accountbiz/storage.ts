/**
 * Local demo storage. Nothing here is an authentication credential.
 * A corrupt entry or disabled browser storage never blocks the demo.
 */
export function loadValue<T>(key: string, fallback: T, check: (value: unknown) => value is T): T {
  try {
    const raw = localStorage.getItem(key);
    if (!raw) return fallback;
    const value: unknown = JSON.parse(raw);
    return check(value) ? value : fallback;
  } catch { return fallback; }
}

export function saveValue(key: string, value: unknown): void {
  try { localStorage.setItem(key, JSON.stringify(value)); } catch { /* In-memory use still works. */ }
}

export function isRecord(x: unknown): x is Record<string, unknown> {
  return !!x && typeof x === 'object' && !Array.isArray(x);
}
