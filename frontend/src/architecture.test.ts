// NFR-A5: chip text strings live ONLY inside the BE's `domain/chips.py`.
// Frontend must render BE-supplied chip text verbatim; literals here are a
// seam violation. Mirrors `backend/tests/test_architecture.py::
// test_nfr_a5_no_chip_text_outside_chips` for FE-side enforcement.

import { readdirSync, readFileSync, statSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

import { describe, expect, it } from 'vitest'

const SRC_DIR = dirname(fileURLToPath(import.meta.url))

const FORBIDDEN: ReadonlyArray<RegExp> = [
  /["'](morning|afternoon|evening)\s+only["']/g,
  /["'](phone|desktop)\s+only["']/g,
  /["']starts\s+(Mon|Tue|Wed|Thu|Fri|Sat|Sun)["']/g,
]

function* walk(dir: string): Generator<string> {
  for (const entry of readdirSync(dir)) {
    const full = join(dir, entry)
    const stat = statSync(full)
    if (stat.isDirectory()) {
      yield* walk(full)
    } else if (stat.isFile()) {
      yield full
    }
  }
}

function shouldScan(path: string): boolean {
  if (!/\.(ts|tsx)$/.test(path)) return false
  if (/\.test\.(ts|tsx)$/.test(path)) return false
  if (path.endsWith('/setup.ts')) return false
  if (path.endsWith('/architecture.test.ts')) return false
  return true
}

describe('NFR-A5: no chip text literals in production frontend code', () => {
  it('finds zero forbidden chip-text matches under src/', () => {
    const offenders: Array<{ file: string; match: string }> = []
    for (const file of walk(SRC_DIR)) {
      if (!shouldScan(file)) continue
      const text = readFileSync(file, 'utf-8')
      for (const pattern of FORBIDDEN) {
        // matchAll → accumulate every offender, not just the first one per file
        for (const match of text.matchAll(pattern)) {
          offenders.push({ file, match: match[0] })
        }
      }
    }
    expect(offenders, `NFR-A5 violations: ${JSON.stringify(offenders, null, 2)}`).toEqual([])
  })
})
