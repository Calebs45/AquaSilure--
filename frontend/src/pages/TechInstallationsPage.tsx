import { useCallback, useEffect, useMemo, useState } from 'react'
import { CheckCircle2, ClipboardCheck, PlayCircle, Radio, RefreshCw, Wrench } from 'lucide-react'
import { Navigate } from 'react-router-dom'
import { techApi } from '../api/services'
import { getErrorMessage } from '../api/client'
import { useAuth } from '../hooks/useAuth'
import type { InstallationTechnique } from '../types/api'
import { Badge, Button, Card, EmptyState, LoadingBlock, PageHeader } from '../components/ui'
import { formatDateTime } from '../lib/format'

function statusVariant(status: string) {
  if (status === 'COMPLETED') return 'success' as const
  if (status === 'PENDING' || status === 'ASSIGNED') return 'warning' as const
  if (status === 'IN_PROGRESS' || status === 'STATION_ASSOCIATED' || status === 'CONFIG_APPLIED') return 'info' as const
  return 'muted' as const
}

export function TechInstallationsPage() {
  const { isTechnicien, loading: authLoading } = useAuth()
  const [items, setItems] = useState<InstallationTechnique[]>([])
  const [filter, setFilter] = useState('')
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState<number | null>(null)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  const load = useCallback(async (status?: string) => {
    setLoading(true)
    try {
      setItems(await techApi.installations(status))
      setError('')
    } catch (err) { setError(getErrorMessage(err)) } finally { setLoading(false) }
  }, [])

  useEffect(() => { if (!authLoading && isTechnicien) void load(filter || undefined) }, [authLoading, filter, isTechnicien, load])

  const counters = useMemo(() => ({
    pending: items.filter((item) => item.statut === 'PENDING').length,
    progress: items.filter((item) => ['IN_PROGRESS', 'STATION_ASSOCIATED', 'CONFIG_APPLIED'].includes(item.statut)).length,
    complete: items.filter((item) => item.statut === 'COMPLETED').length,
  }), [items])

  if (!authLoading && !isTechnicien) return <Navigate to="/" replace />

  async function start(item: InstallationTechnique) {
    setBusy(item.id_installation)
    try {
      await techApi.startInstallation(item.id_installation)
      setMessage(`Installation ${item.nom_bassin || item.id_installation} démarrée.`)
      await load(filter || undefined)
    } catch (err) { setError(getErrorMessage(err)) } finally { setBusy(null) }
  }

  async function complete(item: InstallationTechnique) {
    setBusy(item.id_installation)
    try {
      await techApi.completeInstallation(item.id_installation, { notes: 'Validation technique depuis l’interface AquaSilure.' })
      setMessage('Installation validée : le bassin est maintenant ONLINE.')
      await load(filter || undefined)
    } catch (err) { setError(getErrorMessage(err)) } finally { setBusy(null) }
  }

  return (
    <div className="page">
      <PageHeader title="Installations IoT" subtitle="Cycle technique : code bassin, association station, configuration, accusé de réception, tests et validation." actions={<Button variant="ghost" onClick={() => void load(filter || undefined)}><RefreshCw size={16} /> Actualiser</Button>} />
      {error && <p className="error-text">{error}</p>}{message && <div className="success-banner"><CheckCircle2 size={18} />{message}</div>}
      <div className="grid grid-3"><Card><div className="tech-kpi"><span>À réaliser</span><strong>{counters.pending}</strong></div></Card><Card><div className="tech-kpi"><span>En cours</span><strong>{counters.progress}</strong></div></Card><Card><div className="tech-kpi"><span>Terminées</span><strong>{counters.complete}</strong></div></Card></div>
      <Card title="Filtrer les installations"><div className="installation-filter"><label className="field"><span className="label">État</span><select className="input" value={filter} onChange={(event) => setFilter(event.target.value)}><option value="">Toutes les installations</option><option value="PENDING">À réaliser</option><option value="IN_PROGRESS">En cours</option><option value="STATION_ASSOCIATED">Station associée</option><option value="CONFIG_APPLIED">Configuration appliquée</option><option value="COMPLETED">Terminées</option></select></label><div className="context-note"><ClipboardCheck size={18} /><span>Une installation ne peut être terminée qu’après l’ACK de configuration envoyé par la station.</span></div></div></Card>
      <Card title={<span className="title-with-icon"><Wrench size={16} /> Installations</span>}>
        {loading ? <LoadingBlock rows={7} /> : items.length === 0 ? <EmptyState title="Aucune installation" hint="Les codes d’installation générés depuis un bassin prêt apparaîtront ici." /> : <div className="installation-list">{items.map((item) => <article key={item.id_installation} className="installation-row"><div className="installation-icon"><Radio size={18} /></div><div className="installation-main"><div><strong>{item.nom_bassin || 'Bassin'}</strong><Badge variant={statusVariant(item.statut)}>{item.statut}</Badge></div><span>{item.nom_exploitation || 'Exploitation'} · Configuration v{item.configuration_version || '—'}</span><small>Code : <b className="mono">{item.code_installation || '—'}</b> · créée le {formatDateTime(item.date_creation)}</small>{item.id_station && <small>Station associée à cette installation</small>}</div><div className="installation-actions">{item.statut === 'PENDING' && <Button className="btn-sm" onClick={() => void start(item)} loading={busy === item.id_installation}><PlayCircle size={14} /> Démarrer</Button>}{['IN_PROGRESS', 'STATION_ASSOCIATED', 'CONFIG_APPLIED'].includes(item.statut) && <Button className="btn-sm" variant="ghost" onClick={() => void complete(item)} loading={busy === item.id_installation}>Valider</Button>}</div></article>)}</div>}
      </Card>
    </div>
  )
}
