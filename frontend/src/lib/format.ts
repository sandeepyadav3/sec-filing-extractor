import type { MetricValue, Scale } from '../types/api'

const SCALE_MULTIPLIER: Record<Scale, number> = {
  ones: 1,
  thousands: 1_000,
  millions: 1_000_000,
  billions: 1_000_000_000,
}

export function scaledValue(field: MetricValue): number | null {
  if (field.value === null) return null
  if (field.unit === 'YEAR') return field.value
  return field.value * SCALE_MULTIPLIER[field.scale]
}

export function formatUsd(field: MetricValue): string {
  const v = scaledValue(field)
  if (v === null) return '—'
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    maximumFractionDigits: 0,
  }).format(v)
}

export function formatMetric(field: MetricValue): string {
  if (field.value === null) return '—'
  if (field.unit === 'YEAR') {
    return String(Math.round(field.value))
  }
  return formatUsd(field)
}

export function formatDisplayNumber(
  value: number | null,
  unit: 'USD' | 'YEAR',
): string {
  if (value === null) return '—'
  if (unit === 'YEAR') return String(Math.round(value))
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    maximumFractionDigits: 0,
  }).format(value)
}

export function formatConfidence(c: number): string {
  return `${Math.round(c * 100)}%`
}

export function formatDate(iso: string): string {
  return new Date(iso).toLocaleString(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  })
}
