import { useCallback, useEffect, useState, type ReactNode } from 'react'
import { Link, useParams } from 'react-router-dom'
import { Battery, RefreshCw, Signal, Wifi } from 'lucide-react'
import { supervisionApi } from '../api/services'
import { getErrorMessage } from '../api/client'
import type { StationSupervision } from '../types/api'
import { Badge, Button, Card, EmptyState, LoadingBlock, PageHeader, ScoreRing } from '../components/ui'
import { formatDateTime, formatNumber, formatRelative, formatUptime, seuilVariant } from '../lib/format'

export function StationSupervisionPage() {
  const { id } = useParams()
  const idStation = Number(id)
  const [data, setData] = useState<StationSupervision | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const load = useCallback(async () => {
    if (!idStation) return
    try {
      setData(await supervisionApi.station(idStation))
      setError('')
    } catch (e) {
      setError(getErrorMessage(e))
    } finally {
      setLoading(false)
    }
  }, [idStation])

  useEffect(() => {
    void load()
    const t = window.setInterval(() => void load(), 20000)
    return () => window.clearInterval(t)
  }, [load])

  if (loading && !data) {
    return (
      <div className="page">
        <PageHeader title="Station IoT" />
        <Card><LoadingBlock /></Card>
      </div>
    )
  }

  if (!data) {
    return (
      <div className="page">
        <PageHeader title="Station IoT" />
        <Card><p className="error-text">{error || 'Station introuvable'}</p></Card>
      </div>
    )
  }

  return (
    <div className="page">
      <PageHeader
        title={data.nom}
        breadcrumbs={[
          { label: 'Accueil', to: '/' },
          { label: data.nom_bassin || 'Bassin', to: `/bassins/${data.id_bassin}` },
          { label: data.nom },
        ]}
        subtitle={
          <span>
            {data.identifiant_station}
            {data.nom_bassin && (
              <>
                {' · '}
                <Link to={`/bassins/${data.id_bassin}`} style={{ color: 'var(--primary)' }}>
                  {data.nom_bassin}
                </Link>
              </>
            )}
            {' · '}
            Dernière activité {formatRelative(data.derniere_activite)}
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
          <div style={{ display: 'flex', gap: 16, alignItems: 'center' }}>
            <ScoreRing score={data.health.score} label="Tech" />
            <div>
              <div className="muted" style={{ fontSize: '0.85rem' }}>Health Score technique</div>
              <div style={{ fontSize: '1.25rem', fontWeight: 700 }}>{data.health.label}</div>
              <div style={{ marginTop: 8 }}>
                <Badge variant={data.statut === 'EN_LIGNE' ? 'success' : 'danger'}>{data.statut}</Badge>
              </div>
            </div>
          </div>
        </Card>

        <Card title="Communication">
          <div style={{ display: 'grid', gap: 10 }}>
            <Row icon={<Wifi size={16} />} label="SSID" value={data.ssid || '—'} />
            <Row icon={<Signal size={16} />} label="RSSI" value={data.rssi_wifi != null ? `${data.rssi_wifi} dBm` : '—'} />
            <Row icon={<Wifi size={16} />} label="IP locale" value={data.ip_locale || '—'} />
            <Row icon={<Signal size={16} />} label="Firmware" value={data.version_firmware || '—'} />
          </div>
        </Card>

        <Card title="Matériel">
          <div style={{ display: 'grid', gap: 10 }}>
            <Row icon={<Battery size={16} />} label="Batterie" value={data.batterie_pct != null ? `${formatNumber(data.batterie_pct, 0)} %` : '—'} />
            <Row icon={<Battery size={16} />} label="Tension" value={data.tension_v != null ? `${formatNumber(data.tension_v, 2)} V` : '—'} />
            <Row icon={<Signal size={16} />} label="Uptime" value={formatUptime(data.uptime_secondes)} />
            <Row icon={<Signal size={16} />} label="Redémarrages" value={String(data.nb_redemarrages ?? 0)} />
            <div className="dim" style={{ fontSize: '0.82rem' }}>
              S/N {data.numero_serie || '—'} · MAC {data.adresse_mac || '—'}
            </div>
          </div>
        </Card>
      </div>

      <div className="grid grid-2">
        <Card title="Capteurs connectés">
          {data.capteurs.length === 0 ? (
            <EmptyState title="Aucun capteur" />
          ) : (
            <table className="table">
              <thead>
                <tr>
                  <th>Libellé</th>
                  <th>GPIO</th>
                  <th>Statut</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {data.capteurs.map((c) => (
                  <tr key={String(c.id_capteur)}>
                    <td>
                      <div style={{ fontWeight: 600 }}>{String(c.libelle || c.code_capteur)}</div>
                      <div className="dim" style={{ fontSize: '0.8rem' }}>{String(c.type_capteur)}</div>
                    </td>
                    <td className="mono">{String(c.gpio || '—')}</td>
                    <td>
                      <Badge variant={String(c.statut) === 'ACTIF' ? 'success' : 'warning'}>
                        {String(c.statut)}
                      </Badge>
                    </td>
                    <td>
                      <Link to={`/capteurs/${c.id_capteur}`} style={{ color: 'var(--primary)' }}>
                        Ouvrir
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Card>

        <Card title="Flux temps réel">
          {data.flux_recent.length === 0 ? (
            <EmptyState title="Aucun flux récent" />
          ) : (
            <div style={{ display: 'grid', gap: 8, maxHeight: 360, overflow: 'auto' }}>
              {data.flux_recent.map((f, i) => (
                <div
                  key={i}
                  style={{
                    display: 'grid',
                    gridTemplateColumns: '90px 1fr auto',
                    gap: 10,
                    fontSize: '0.9rem',
                  }}
                >
                  <span className="dim mono" style={{ fontSize: '0.75rem' }}>
                    {String(f.date_mesure || '').slice(11, 19) || '—'}
                  </span>
                  <span>{String(f.libelle || f.type_capteur)}</span>
                  <strong>
                    {formatNumber(Number(f.valeur))} {String(f.unite || '')}
                  </strong>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>

      <div className="grid grid-2">
        <Card title="Journaux techniques">
          {data.journaux.length === 0 ? (
            <EmptyState title="Aucun journal" />
          ) : (
            <div style={{ display: 'grid', gap: 8, maxHeight: 280, overflow: 'auto' }}>
              {data.journaux.map((j, i) => (
                <div key={i} style={{ borderBottom: '1px solid var(--border)', paddingBottom: 8 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', gap: 8 }}>
                    <strong>{String(j.type_evenement)}</strong>
                    <Badge
                      variant={
                        String(j.niveau) === 'CRITIQUE' || String(j.niveau) === 'ERREUR'
                          ? 'danger'
                          : String(j.niveau) === 'AVERTISSEMENT'
                            ? 'warning'
                            : 'muted'
                      }
                    >
                      {String(j.niveau)}
                    </Badge>
                  </div>
                  <div className="muted" style={{ fontSize: '0.85rem' }}>{String(j.message)}</div>
                  <div className="dim" style={{ fontSize: '0.75rem' }}>
                    {formatDateTime(String(j.date_creation || ''))}
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>

        <Card title="Timeline">
          {data.timeline.length === 0 ? (
            <EmptyState title="Aucun événement" />
          ) : (
            <div style={{ display: 'grid', gap: 10, maxHeight: 280, overflow: 'auto' }}>
              {data.timeline.map((e, i) => (
                <div key={i}>
                  <div className="dim mono" style={{ fontSize: '0.75rem' }}>
                    {formatDateTime(e.date_evenement)}
                  </div>
                  <div style={{ fontWeight: 600 }}>{e.titre}</div>
                  <div className="muted" style={{ fontSize: '0.85rem' }}>
                    {e.type_evenement} · {e.niveau}
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>

      <Card title="Maintenance">
        <div className="muted">
          Dernière maintenance : {formatDateTime(data.date_derniere_maintenance) || '—'}
          {' · '}
          Installation : {data.date_installation || '—'}
        </div>
        <div className="dim" style={{ marginTop: 8, fontSize: '0.85rem' }}>
          Health technique : {seuilVariant(data.health.label)} — détails calculés côté API
          (signal, batterie, fraîcheur, capteurs actifs, redémarrages).
        </div>
      </Card>
    </div>
  )
}

function Row({
  icon,
  label,
  value,
}: {
  icon: ReactNode
  label: string
  value: string
}) {
  return (
    <div style={{ display: 'flex', justifyContent: 'space-between', gap: 12, alignItems: 'center' }}>
      <span className="muted" style={{ display: 'inline-flex', alignItems: 'center', gap: 8 }}>
        {icon} {label}
      </span>
      <strong className="mono" style={{ fontSize: '0.9rem' }}>{value}</strong>
    </div>
  )
}
