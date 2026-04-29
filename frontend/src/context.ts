// Browser context: computeNow() and computeDevice() — single source of truth
// for `now` and `device` values sent to the backend on every list request.
// Story 3.1 will add override hooks for the demo panel; this file owns the
// no-override defaults.

import type { RequestDevice } from './api'

const pad = (n: number): string => String(n).padStart(2, '0')

/**
 * ISO 8601 wall-clock string with `T` separator and seconds — no `Z`, no offset.
 * The BE rejects bare-date strings (no `T`) and tz-aware strings (any offset
 * or `Z` suffix), so we hand-format from local components.
 *
 * Do NOT use `Date.toISOString()` — it returns UTC with `Z`, which 422s.
 */
export function computeNow(): string {
  const d = new Date()
  return (
    `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}` +
    `T${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
  )
}

const PHONE_UA = /iPhone|Android|iPad|iPod|Mobile/i
const PHONE_VIEWPORT_THRESHOLD = 768

/**
 * Two-signal device detection per FR29: phone if either UA matches a mobile
 * pattern OR viewport width is below the threshold; desktop otherwise.
 */
export function computeDevice(): RequestDevice {
  const isMobileUA = PHONE_UA.test(navigator.userAgent)
  const isNarrow = window.innerWidth < PHONE_VIEWPORT_THRESHOLD
  return isMobileUA || isNarrow ? 'phone' : 'desktop'
}
