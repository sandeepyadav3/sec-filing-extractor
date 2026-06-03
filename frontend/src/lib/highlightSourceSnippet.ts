import type { MetricUnit, MetricValue } from '../types/api'

export type SnippetSegment =
  | { kind: 'text'; text: string }
  | { kind: 'highlight'; text: string }

export interface HighlightedSnippet {
  segments: SnippetSegment[]
  matched: boolean
}

function escapeRegex(text: string): string {
  return text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
}

function parseNumericToken(raw: string): number | null {
  let token = raw.trim()
  if (!token) return null

  let negative = false
  if (token.startsWith('(') && token.endsWith(')')) {
    negative = true
    token = token.slice(1, -1).trim()
  } else if (token.startsWith('-')) {
    negative = true
    token = token.slice(1).trim()
  }

  token = token.replace(/^\$/, '').replace(/,/g, '').trim()
  if (!token || !/^-?\d+(\.\d+)?$/.test(token)) return null

  const value = Number(token)
  if (!Number.isFinite(value)) return null
  return negative ? -value : value
}

function valuesMatch(parsed: number, target: number, unit: MetricUnit): boolean {
  if (unit === 'YEAR') {
    return Math.round(parsed) === Math.round(target)
  }
  if (parsed === target) return true
  const tolerance = Math.max(1e-9, Math.abs(target) * 1e-6)
  return Math.abs(parsed - target) <= tolerance
}

/** Number-like tokens as they appear in 10-K text (with $, commas, parentheses). */
const NUMBER_TOKEN_RE =
  /\(\s*\$?\s*[\d,]+(?:\.\d+)?\s*\)|\(\s*[\d,]+(?:\.\d+)?\s*\)|\$?\s*[\d,]+(?:\.\d+)?/g

function formatWithCommas(n: number): string {
  const [intPart, frac] = String(n).split('.')
  const withCommas = intPart.replace(/\B(?=(\d{3})+(?!\d))/g, ',')
  return frac != null ? `${withCommas}.${frac}` : withCommas
}

function literalPatterns(value: number, unit: MetricUnit): string[] {
  const abs = Math.abs(value)
  const isInt = Math.abs(value - Math.round(value)) < 1e-9
  const patterns = new Set<string>()

  const plain = isInt ? String(Math.round(value)) : String(value)
  const plainAbs = isInt ? String(Math.round(abs)) : String(abs)
  const comma = formatWithCommas(isInt ? Math.round(abs) : abs)
  const commaSigned = value < 0 ? `-${comma}` : comma

  patterns.add(plain)
  patterns.add(plainAbs)
  patterns.add(comma)
  patterns.add(commaSigned)

  if (unit === 'USD') {
    patterns.add(`$${comma}`)
    patterns.add(`$ ${comma}`)
    patterns.add(`($${comma})`)
    patterns.add(`(${comma})`)
    patterns.add(`( ${comma} )`)
  }

  if (unit === 'YEAR' && isInt) {
    patterns.add(String(Math.round(value)))
  }

  return [...patterns].sort((a, b) => b.length - a.length)
}

function findLiteralMatch(
  snippet: string,
  value: number,
  unit: MetricUnit,
): { start: number; end: number } | null {
  for (const pattern of literalPatterns(value, unit)) {
    const re = new RegExp(escapeRegex(pattern))
    const match = re.exec(snippet)
    if (match && match.index != null) {
      const parsed = parseNumericToken(match[0])
      if (parsed != null && valuesMatch(parsed, value, unit)) {
        return { start: match.index, end: match.index + match[0].length }
      }
    }
  }
  return null
}

function findNumericTokenMatch(
  snippet: string,
  value: number,
  unit: MetricUnit,
): { start: number; end: number } | null {
  const matches: { start: number; end: number; len: number }[] = []

  for (const match of snippet.matchAll(NUMBER_TOKEN_RE)) {
    if (match.index == null) continue
    const text = match[0]
    const parsed = parseNumericToken(text)
    if (parsed == null || !valuesMatch(parsed, value, unit)) continue
    matches.push({
      start: match.index,
      end: match.index + text.length,
      len: text.length,
    })
  }

  if (matches.length === 0) return null
  matches.sort((a, b) => b.len - a.len || a.start - b.start)
  const best = matches[0]
  return { start: best.start, end: best.end }
}

function findMatchRange(
  snippet: string,
  value: number,
  unit: MetricUnit,
): { start: number; end: number } | null {
  return (
    findLiteralMatch(snippet, value, unit) ??
    findNumericTokenMatch(snippet, value, unit)
  )
}

export function highlightSnippetForMetric(
  snippet: string,
  field: MetricValue,
): HighlightedSnippet {
  if (!snippet) {
    return { segments: [], matched: false }
  }

  if (field.value === null) {
    return { segments: [{ kind: 'text', text: snippet }], matched: false }
  }

  const range = findMatchRange(snippet, field.value, field.unit)
  if (!range) {
    return { segments: [{ kind: 'text', text: snippet }], matched: false }
  }

  const segments: SnippetSegment[] = []
  if (range.start > 0) {
    segments.push({ kind: 'text', text: snippet.slice(0, range.start) })
  }
  segments.push({
    kind: 'highlight',
    text: snippet.slice(range.start, range.end),
  })
  if (range.end < snippet.length) {
    segments.push({ kind: 'text', text: snippet.slice(range.end) })
  }

  return { segments, matched: true }
}
