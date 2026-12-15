// Lightweight in-app event bus for cross-page UI refreshes.
// Keeps layout badges in sync immediately after a business action,
// instead of waiting for the next polling cycle.

const listeners = new Map()

export function on(event, handler) {
  if (!listeners.has(event)) listeners.set(event, new Set())
  listeners.get(event).add(handler)
}

export function off(event, handler) {
  listeners.get(event)?.delete(handler)
}

export function emit(event, payload) {
  listeners.get(event)?.forEach((handler) => handler(payload))
}
