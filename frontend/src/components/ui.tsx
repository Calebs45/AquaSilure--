import type { ButtonHTMLAttributes, CSSProperties, ReactNode } from 'react'
import clsx from 'clsx'
import { Link } from 'react-router-dom'
import { Loader2 } from 'lucide-react'

export function Badge({
  children,
  variant = 'muted',
}: {
  children: ReactNode
  variant?: 'success' | 'warning' | 'danger' | 'info' | 'muted' | 'violet'
}) {
  return <span className={clsx('badge', `badge-${variant}`)}>{children}</span>
}

export function Button({
  children,
  variant = 'primary',
  loading,
  className,
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: 'primary' | 'ghost' | 'danger'
  loading?: boolean
}) {
  return (
    <button
      className={clsx(
        'btn',
        variant === 'ghost' && 'btn-ghost',
        variant === 'danger' && 'btn-danger',
        className,
      )}
      disabled={loading || props.disabled}
      {...props}
    >
      {loading && <Loader2 size={16} className="spin" />}
      {children}
    </button>
  )
}

export function Card({
  children,
  title,
  action,
  style,
  className,
}: {
  children: ReactNode
  title?: ReactNode
  action?: ReactNode
  style?: CSSProperties
  className?: string
}) {
  return (
    <section className={clsx('card fade-in', className)} style={style}>
      {(title || action) && (
        <div className="card-head">
          {title ? <h3 className="card-title">{title}</h3> : <span />}
          {action}
        </div>
      )}
      {children}
    </section>
  )
}

export function KpiCard({
  label,
  value,
  hint,
  delta,
  icon,
  tone = 'cyan',
}: {
  label: string
  value: ReactNode
  hint?: ReactNode
  delta?: ReactNode
  icon?: ReactNode
  tone?: 'cyan' | 'blue' | 'green' | 'violet' | 'amber' | 'rose'
}) {
  return (
    <div className={clsx('card kpi', `tone-${tone}`)}>
      <div className="kpi-top">
        <div>
          <div className="kpi-label">{label}</div>
          <div className="kpi-value">{value}</div>
        </div>
        {icon && <div className="kpi-ico">{icon}</div>}
      </div>
      <div className="kpi-foot">
        <span>{hint}</span>
        {delta && <span>{delta}</span>}
      </div>
    </div>
  )
}

export function Stat({
  label,
  value,
  hint,
  accent,
}: {
  label: string
  value: ReactNode
  hint?: ReactNode
  accent?: string
}) {
  return (
    <div>
      <div className="muted" style={{ fontSize: '0.82rem', marginBottom: 4 }}>
        {label}
      </div>
      <div
        style={{
          fontSize: '1.55rem',
          fontWeight: 750,
          letterSpacing: '-0.03em',
          color: accent || 'var(--text)',
        }}
      >
        {value}
      </div>
      {hint && (
        <div className="dim" style={{ fontSize: '0.8rem', marginTop: 4 }}>
          {hint}
        </div>
      )}
    </div>
  )
}

export function EmptyState({ title, hint }: { title: string; hint?: string }) {
  return (
    <div className="empty">
      <div style={{ fontWeight: 650, marginBottom: 6, color: 'var(--text-2)' }}>{title}</div>
      {hint && <div className="muted">{hint}</div>}
    </div>
  )
}

export function LoadingBlock({ rows = 3 }: { rows?: number }) {
  return (
    <div style={{ display: 'grid', gap: 10 }}>
      {Array.from({ length: rows }).map((_, i) => (
        <div key={i} className="skeleton" style={{ height: 16, width: `${92 - i * 8}%` }} />
      ))}
    </div>
  )
}

export function ScoreRing({
  score,
  size = 128,
  label,
  track = 'rgba(255,255,255,0.07)',
}: {
  score: number
  size?: number
  label?: string
  track?: string
}) {
  const stroke = 11
  const r = (size - stroke) / 2
  const c = 2 * Math.PI * r
  const pct = Math.max(0, Math.min(100, score || 0))
  const offset = c - (pct / 100) * c
  const color =
    pct >= 85 ? 'var(--emerald)' : pct >= 60 ? 'var(--amber)' : 'var(--rose)'

  return (
    <div style={{ width: size, height: size, position: 'relative', flex: '0 0 auto' }}>
      <svg width={size} height={size} style={{ transform: 'rotate(-90deg)' }}>
        <defs>
          <linearGradient id={`ring-${Math.round(pct)}-${size}`} x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#38bdf8" />
            <stop offset="55%" stopColor="#2dd4bf" />
            <stop offset="100%" stopColor={color} />
          </linearGradient>
        </defs>
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke={track}
          strokeWidth={stroke}
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke={`url(#ring-${Math.round(pct)}-${size})`}
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeDasharray={c}
          strokeDashoffset={offset}
          style={{ filter: 'drop-shadow(0 0 10px rgba(45,212,191,.25))' }}
        />
      </svg>
      <div
        style={{
          position: 'absolute',
          inset: 0,
          display: 'grid',
          placeItems: 'center',
          textAlign: 'center',
        }}
      >
        <div>
          <div style={{ fontSize: size * 0.22, fontWeight: 780, lineHeight: 1, letterSpacing: '-0.04em' }}>
            {Math.round(pct)}
            <span style={{ fontSize: size * 0.1, color: 'var(--text-3)' }}>%</span>
          </div>
          {label && (
            <div className="muted" style={{ fontSize: 11, marginTop: 3, fontWeight: 600 }}>
              {label}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

export function PageHeader({
  title,
  subtitle,
  actions,
  breadcrumbs,
}: {
  title: ReactNode
  subtitle?: ReactNode
  actions?: ReactNode
  breadcrumbs?: Array<{ label: string; to?: string }>
}) {
  return (
    <div className="page-header fade-in">
      <div>
        {breadcrumbs && breadcrumbs.length > 0 && (
          <nav className="breadcrumbs" aria-label="Fil d’Ariane">
            {breadcrumbs.map((item, index) => (
              <span key={`${item.label}-${index}`}>
                {item.to ? <Link to={item.to}>{item.label}</Link> : item.label}
                {index < breadcrumbs.length - 1 && <i>/</i>}
              </span>
            ))}
          </nav>
        )}
        <h1 className="page-title">{title}</h1>
        {subtitle && <p className="page-subtitle">{subtitle}</p>}
      </div>
      {actions && <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>{actions}</div>}
    </div>
  )
}

export function SectionLabel({ children }: { children: ReactNode }) {
  return <div className="nav-section-label">{children}</div>
}
