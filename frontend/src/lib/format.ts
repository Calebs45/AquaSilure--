import { formatDistanceToNow, format, parseISO, isValid } from 'date-fns'
import { fr } from 'date-fns/locale'

export function parseDate(value?: string | null): Date | null {
  if (!value) return null
  try {
    const d = parseISO(value)
    return isValid(d) ? d : null
  } catch {
    return null
  }
}

export function formatDateTime(value?: string | null): string {
  const d = parseDate(value)
  if (!d) return '—'
  return format(d, 'dd MMM yyyy HH:mm', { locale: fr })
}

export function formatRelative(value?: string | null): string {
  const d = parseDate(value)
  if (!d) return 'jamais'
  return formatDistanceToNow(d, { addSuffix: true, locale: fr })
}

export function formatNumber(value?: number | null, digits = 1): string {
  if (value === null || value === undefined || Number.isNaN(value)) return '—'
  return value.toLocaleString('fr-FR', {
    maximumFractionDigits: digits,
    minimumFractionDigits: 0,
  })
}

export function formatSigned(value?: number | null, digits = 2): string {
  if (value === null || value === undefined || Number.isNaN(value)) return '—'
  const sign = value > 0 ? '+' : ''
  return `${sign}${formatNumber(value, digits)}`
}

export function formatUptime(seconds?: number | null): string {
  if (seconds === null || seconds === undefined) return '—'
  const d = Math.floor(seconds / 86400)
  const h = Math.floor((seconds % 86400) / 3600)
  const m = Math.floor((seconds % 3600) / 60)
  if (d > 0) return `${d}j ${h}h`
  if (h > 0) return `${h}h ${m}m`
  return `${m} min`
}

export function seuilVariant(statut?: string): 'success' | 'warning' | 'danger' | 'muted' | 'info' {
  switch ((statut || '').toUpperCase()) {
    case 'NORMAL':
    case 'OK':
    case 'EXCELLENT':
    case 'BON':
      return 'success'
    case 'AVERTISSEMENT':
    case 'A_SURVEILLER':
    case 'A SURVEILLER':
      return 'warning'
    case 'CRITIQUE':
    case 'DEGRADE':
      return 'danger'
    case 'INCONNU':
      return 'muted'
    default:
      return 'info'
  }
}

export function graviteVariant(g?: string): 'success' | 'warning' | 'danger' | 'info' | 'muted' {
  switch ((g || '').toUpperCase()) {
    case 'CRITIQUE':
      return 'danger'
    case 'AVERTISSEMENT':
      return 'warning'
    case 'INFORMATION':
      return 'info'
    default:
      return 'muted'
  }
}
