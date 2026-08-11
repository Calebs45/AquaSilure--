import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { techApi } from '../api/services'
import { getErrorMessage } from '../api/client'
import { useAuth } from '../hooks/useAuth'
import { Badge, Card, EmptyState, LoadingBlock, PageHeader, Stat } from '../components/ui'
import { formatRelative } from '../lib/format'
import type { TechStation } from '../types/api'
import { Navigate } from 'react-router-dom'

export function TechFleetPage() {
  const { isTechnicien, loading: authLoading } = useAuth()
  const [fleet, setFleet] = useState<Record<string, number> | null>(null)
  const [stations, setStations] = useState<TechStation[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    if (authLoading || !isTechnicien) return
    ;(async () => {
      try {
        const [f, s] = await Promise.all([techApi.fleet(), techApi.stations()])
        setFleet(f)
        setStations(s)
      } catch (e) {
        setError(getErrorMessage(e))
      } finally {
        setLoading(false)
      }
    })()
  }, [authLoading, isTechnicien])

  if (!authLoading && !isTechnicien) return <Navigate to="/" replace />

  return (
    <div className="page">
      <PageHeader
        title="Parc stations IoT"
        subtitle="Vue technicien AquaSilure — supervision multi-fermes"
      />
      {error && <p className="error-text">{error}</p>}
      {loading ? (
        <Card><LoadingBlock /></Card>
      ) : (
        <>
          <div className="grid grid-4">
            <Card><Stat label="Exploitations" value={fleet?.exploitations ?? 0} /></Card>
            <Card><Stat label="Stations" value={fleet?.stations_total ?? 0} /></Card>
            <Card><Stat label="En ligne" value={fleet?.stations_en_ligne ?? 0} accent="var(--success)" /></Card>
            <Card><Stat label="Hors ligne" value={fleet?.stations_hors_ligne ?? 0} accent="var(--danger)" /></Card>
          </div>

          <Card title="Stations">
            {stations.length === 0 ? (
              <EmptyState title="Aucune station" />
            ) : (
              <table className="table">
                <thead>
                  <tr>
                    <th>Nom</th>
                    <th>Identifiant</th>
                    <th>Statut</th>
                    <th>Firmware</th>
                    <th>Activité</th>
                    <th></th>
                  </tr>
                </thead>
                <tbody>
                  {stations.map((s) => (
                    <tr key={String(s.id_station)}>
                      <td style={{ fontWeight: 600 }}>{String(s.nom)}</td>
                      <td className="mono">{String(s.identifiant_station)}</td>
                      <td>
                        <Badge variant={String(s.statut) === 'EN_LIGNE' ? 'success' : 'danger'}>
                          {String(s.statut)}
                        </Badge>
                      </td>
                      <td>{String(s.version_firmware || '—')}</td>
                      <td className="dim">{formatRelative(String(s.derniere_activite || ''))}</td>
                      <td>
                        <Link to={`/tech/stations/${s.id_station}`} style={{ color: 'var(--primary)' }}>
                          Gérer
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </Card>
        </>
      )}
    </div>
  )
}
