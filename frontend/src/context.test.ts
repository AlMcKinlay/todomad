import { afterEach, describe, expect, it, vi } from 'vitest'

import { computeDevice, computeNow } from './context'

describe('computeNow', () => {
  afterEach(() => {
    vi.useRealTimers()
  })

  it('returns ISO 8601 wall-clock string with T separator and seconds, no Z, no offset', () => {
    const now = computeNow()
    expect(now).toMatch(/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$/)
    expect(now).not.toContain('Z')
    expect(now).not.toContain('+')
  })

  it('formats local components zero-padded', () => {
    // Pick a date with single-digit month, day, hour, minute, second so the
    // padding is exercised. Timezone-agnostic: we read whatever local time
    // the fake timer reports.
    vi.useFakeTimers()
    vi.setSystemTime(new Date(2026, 0, 5, 3, 4, 5)) // Jan 5 03:04:05 local
    expect(computeNow()).toBe('2026-01-05T03:04:05')
  })
})

describe('computeDevice', () => {
  // Capture happy-dom defaults so we can restore between tests; without this,
  // the last-set values leak across tests (and potentially across files in the
  // same Vitest worker), making ordering implicit.
  const defaultUA = navigator.userAgent
  const defaultWidth = window.innerWidth

  const setUA = (ua: string) => {
    Object.defineProperty(navigator, 'userAgent', { value: ua, configurable: true })
  }
  const setWidth = (w: number) => {
    Object.defineProperty(window, 'innerWidth', { value: w, configurable: true })
  }

  afterEach(() => {
    setUA(defaultUA)
    setWidth(defaultWidth)
  })

  it('returns "phone" for an iPhone UA on a wide viewport', () => {
    setUA('Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605')
    setWidth(1280)
    expect(computeDevice()).toBe('phone')
  })

  it('returns "phone" for an Android UA', () => {
    setUA('Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36')
    setWidth(1280)
    expect(computeDevice()).toBe('phone')
  })

  it('returns "phone" for a desktop UA on a narrow viewport (resized window)', () => {
    setUA('Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/605')
    setWidth(600)
    expect(computeDevice()).toBe('phone')
  })

  it('returns "desktop" for a desktop UA on a wide viewport', () => {
    setUA('Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/605')
    setWidth(1280)
    expect(computeDevice()).toBe('desktop')
  })
})
