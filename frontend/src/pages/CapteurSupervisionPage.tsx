import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { AlertTriangle, RefreshCw } from 'lucide-react'
import { supervisionApi } from '../api/services'
import { getErrorMessage } from '../api/client'
import type { CapteurSupervision } from '../types/api'
import { Badge, Button, Card, EmptyState, LoadingBlock, PageHeader, ScoreRing } from '../components/ui'
import { formatDateTime, formatNumber, formatRelative } from '../lib/format'

export function CapteurSupervisionPage() {
  const { id } = useParams()
  const idCapteur = Number(id)
  const [data, setData] = useState<CapteurSupervision | null>(null)
  const [hours, setHours] = useState(24)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const load = useCallback(async () => {
    if (!idCapteur) return
    try {
      setData(await supervisionApi.capteur(idCapteur, hours))
      setError('')
    } catch (e) {
      setError(getErrorMessage(e))
    } finally {
      setLoading(false)
    }
  }, [hours, idCapteur])

  useEffect(() => {
    void load()
  }, [load])

  const chartData = useMemo(
    () =>
      (data?.serie || []).map((p) => ({
        t: new Date(p.date_mesure).toLocaleString('fr-FR', {
          day: '2-digit',
          month: '2-digit',
          hour: '2-digit',
          minute: '2-digit',
        }),
        valeur: p.valeur,
      })),
    [data],
  )

  if (loading && !data) {
    return (
      <div className="page">
        <PageHeader title="Capteur" />
        <Card><LoadingBlock /></Card>
      </div>
    )
  }

  if (!data) {
    return (
      <div className="page">
        <PageHeader title="Capteur" />
        <Card><p className="error-text">{error || 'Capteur introuvable'}</p></Card>
      </div>
    )
  }

  return (
    <div className="page">
      <PageHeader
        title={data.libelle}
        breadcrumbs={[
          { label: 'Accueil', to: '/' },
          ...(data.nom_bassin && data.id_bassin ? [{ label: data.nom_bassin, to: `/bassins/${data.id_bassin}` }] : []),
          { label: data.nom_station || 'Station', to: `/stations/${data.id_station}` },
          { label: data.libelle },
        ]}
        subtitle={
          <span>
            {data.code_capteur}
            {data.nom_station && (
              <>
                {' · '}
                <Link to={`/stations/${data.id_station}`} style={{ color: 'var(--primary)' }}>
                  {data.nom_station}
                </Link>
              </>
            )}
            {data.nom_bassin && data.id_bassin && (
              <>
                {' · '}
                <Link to={`/bassins/${data.id_bassin}`} style={{ color: 'var(--primary)' }}>
                  {data.nom_bassin}
                </Link>
              </>
            )}
          </span>
        }
        actions={
          <Button variant="ghost" onClick={load}>
            <RefreshCw size={16} /> Actualiser
          </Button>
        }
      />

      {error && <p className="error-text">{error}</p>}

      <div className="grid grid-3">
        <Card>
          <div className="muted" style={{ marginBottom: 6 }}>Mesure actuelle</div>
          <div style={{ fontSize: '2rem', fontWeight: 700 }}>
            {formatNumber(data.valeur_actuelle)}{' '}
            <span style={{ fontSize: '1rem', color: 'var(--text-muted)' }}>{data.unite}</span>
          </div>
          <div className="dim" style={{ marginTop: 6 }}>{formatRelative(data.date_mesure)}</div>
          <div style={{ marginTop: 10 }}>
            <Badge variant={data.statut === 'ACTIF' ? 'success' : 'warning'}>{data.statut}</Badge>
          </div>
        </Card>

        <Card>
          <div style={{ display: 'flex', gap: 16, alignItems: 'center' }}>
            <ScoreRing score={data.health.score} label="Health" />
            <div>
              <div className="muted" style={{ fontSize: '0.85rem' }}>Health Score capteur</div>
              <div style={{ fontSize: '1.2rem', fontWeight: 700 }}>{data.health.label}</div>
            </div>
          </div>
        </Card>

        <Card title="Identification">
          <div className="dim" style={{ display: 'grid', gap: 6, fontSize: '0.9rem' }}>
            <div>Type : <strong style={{ color: 'var(--text)' }}>{data.type_capteur}</strong></div>
            <div>Modèle : {data.modele || '—'}</div>
            <div>Fabricant : {data.fabricant || '—'}</div>
            <div>S/N : <span className="mono">{data.numero_serie || '—'}</span></div>
            <div>GPIO : <span className="mono">{data.gpio || '—'}</span></div>
            <div>Calibration : {formatDateTime(data.date_calibrage)}</div>
            <div>Prochaine calib. : {formatDateTime(data.date_prochaine_calibration)}</div>
          </div>
        </Card>
      </div>

      {data.anomalies.length > 0 && (
        <Card>
          <div style={{ display: 'flex', gap: 10, alignItems: 'flex-start' }}>
            <AlertTriangle color="var(--warning)" />
            <div>
              <strong>Anomalies détectées</strong>
              <ul style={{ margin: '8px 0 0', paddingLeft: 18 }}>
                {data.anomalies.map((a) => (
                  <li key={a} className="muted">{a}</li>
                ))}
              </ul>
            </div>
          </div>
        </Card>
      )}

      <Card
        title="Historique des mesures"
        action={
          <div style={{ display: 'flex', gap: 8 }}>
            {[24, 168, 720].map((h) => (
              <Button
                key={h}
                variant={hours === h ? 'primary' : 'ghost'}
                style={{ padding: '0.35rem 0.7rem', fontSize: '0.8rem' }}
                onClick={() => setHours(h)}
              >
                {h === 24 ? '24h' : h === 168 ? '7j' : '30j'}
              </Button>
            ))}
          </div>
        }
      >
        {chartData.length === 0 ? (
          <EmptyState title="Pas de données sur la période" />
        ) : (
          <div style={{ width: '100%', height: 300 }}>
            <ResponsiveContainer>
              <AreaChart data={chartData}>
                <defs>
                  <linearGradient id="cg" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#38bdf8" stopOpacity={0.4} />
                    <stop offset="100%" stopColor="#38bdf8" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid stroke="rgba(255,255,255,0.06)" vertical={false} />
                <XAxis dataKey="t" stroke="#5e7f84" fontSize={10} tickLine={false} minTickGap={30} />
                <YAxis stroke="#5e7f84" fontSize={11} tickLine={false} width={42} />
                <Tooltip
                  contentStyle={{
                    background: '#0f3340',
                    border: '1px solid rgba(125,211,201,0.2)',
                    borderRadius: 10,
                  }}
                />
                <Area type="monotone" dataKey="valeur" stroke="#38bdf8" fill="url(#cg)" strokeWidth={2} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        )}
      </Card>

      <div className="grid grid-2">
        <Card title="Performances">
          <div className="grid grid-2">
            <Metric label="Mesures période" value={String(data.performances.nb_mesures_periode ?? '—')} />
            <Metric label="Invalides" value={String(data.performances.nb_invalides ?? '—')} />
            <Metric
              label="Taux valide"
              value={
                data.performances.taux_valide_pct != null
                  ? `${formatNumber(Number(data.performances.taux_valide_pct), 1)} %`
                  : '—'
              }
            />
            <Metric label="Période" value={`${data.performances.periode_heures ?? hours} h`} />
          </div>
        </Card>

        <Card title="Calibrations">
          {data.calibrations.length === 0 ? (
            <EmptyState title="Aucune calibration enregistrée" hint="Les techniciens enregistrent les calibrations via l'API maintenance." />
          ) : (
            <div style={{ display: 'grid', gap: 8 }}>
              {data.calibrations.map((c, i) => (
                <div key={i} style={{ borderBottom: '1px solid var(--border)', paddingBottom: 8 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', gap: 8 }}>
                    <strong>{String(c.resultat || 'OK')}</strong>
                    <span className="dim" style={{ fontSize: '0.8rem' }}>
                      {formatDateTime(String(c.date_calibration || ''))}
                    </span>
                  </div>
                  <div className="muted" style={{ fontSize: '0.85rem' }}>
                    {String(c.methode || 'Méthode non précisée')}
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>

      <Card title="Timeline">
        {data.timeline.length === 0 ? (
          <EmptyState title="Aucun événement" />
        ) : (
          <div style={{ display: 'grid', gap: 10 }}>
            {data.timeline.map((e, i) => (
              <div key={i} style={{ display: 'grid', gridTemplateColumns: '140px 1fr', gap: 10 }}>
                <div className="dim mono" style={{ fontSize: '0.75rem' }}>{formatDateTime(e.date_evenement)}</div>
                <div>
                  <div style={{ fontWeight: 600 }}>{e.titre}</div>
                  <div className="muted" style={{ fontSize: '0.85rem' }}>
                    {e.type_evenement} · {e.niveau}
                    {e.message ? ` — ${e.message}` : ''}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  )
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <div className="muted" style={{ fontSize: '0.8rem' }}>{label}</div>
      <div style={{ fontSize: '1.2rem', fontWeight: 700 }}>{value}</div>
    </div>
  )
}
