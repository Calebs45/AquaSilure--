import { useCallback, useEffect, useMemo, useState } from 'react'
import { CheckCircle2, CircleDotDashed, Filter, ShieldAlert } from 'lucide-react'
import { alerteApi, bassinApi, exploitationApi } from '../api/services'
import { getErrorMessage } from '../api/client'
import type { Alerte, Bassin, ExploitationWithRole, StatutAlerte } from '../types/api'
import { Badge, Button, Card, EmptyState, LoadingBlock, PageHeader } from '../components/ui'
import { formatDateTime, graviteVariant } from '../lib/format'

type AlertRow = Alerte & { bassinNom: string }

export function AlertesPage() {
  const [exps, setExps] = useState<ExploitationWithRole[]>([])
  const [bassins, setBassins] = useState<Bassin[]>([])
  const [idExp, setIdExp] = useState<number | 'all'>('all')
  const [status, setStatus] = useState<'ACTIVES' | StatutAlerte>('ACTIVES')
  const [alertes, setAlertes] = useState<AlertRow[]>([])
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState<number | null>(null)
  const [error, setError] = useState('')

  const load = useCallback(async (nextExp?: number | 'all', nextStatus?: 'ACTIVES' | StatutAlerte) => {
    setLoading(true)
    try {
      const expId = nextExp ?? idExp
      const currentStatus = nextStatus ?? status
      const expList = await exploitationApi.listMine()
      const scoped = expId === 'all' ? expList : expList.filter((item) => item.id_exploitation === expId)
      const basinGroups = await Promise.all(scoped.map((item) => bassinApi.list(item.id_exploitation)))
      const basinList = basinGroups.flat()
      const response = await Promise.all(basinList.map(async (bassin) => ({ bassin, items: await alerteApi.list(bassin.id_bassin, currentStatus === 'ACTIVES' ? { actives_only: true } : { statut: currentStatus }) })))
      setExps(expList); setBassins(basinList); setIdExp(expId); setStatus(currentStatus)
      setAlertes(response.flatMap(({ bassin, items }) => items.map((item) => ({ ...item, bassinNom: bassin.nom }))).sort((a, b) => b.date_creation.localeCompare(a.date_creation)))
      setError('')
    } catch (err) { setError(getErrorMessage(err)) } finally { setLoading(false) }
  }, [idExp, status])

  useEffect(() => { void load() }, [load])

  const counts = useMemo(() => ({ critical: alertes.filter((item) => item.gravite === 'CRITIQUE').length, pending: alertes.filter((item) => item.statut === 'OUVERTE').length }), [alertes])

  async function setAlertStatus(alert: AlertRow, next: StatutAlerte) {
    setBusy(alert.id_alerte)
    try { await alerteApi.updateStatut(alert.id_alerte, next); await load(idExp, status) } catch (err) { setError(getErrorMessage(err)) } finally { setBusy(null) }
  }

  return (
    <div className="page">
      <PageHeader title="Centre d’alertes" subtitle="Priorisez, prenez en compte et résolvez les alertes générées par l’analyse AquaSilure." />
      {error && <p className="error-text">{error}</p>}
      <Card title="Filtres"><div className="selector-grid selector-grid-wide"><label className="field"><span className="label">Exploitation</span><select className="input" value={idExp} onChange={(event) => void load(event.target.value === 'all' ? 'all' : Number(event.target.value), status)}><option value="all">Toutes les exploitations</option>{exps.map((exp) => <option key={exp.id_exploitation} value={exp.id_exploitation}>{exp.nom}</option>)}</select></label><label className="field"><span className="label">Statut</span><select className="input" value={status} onChange={(event) => void load(idExp, event.target.value as 'ACTIVES' | StatutAlerte)}><option value="ACTIVES">Actives</option><option value="OUVERTE">Ouvertes</option><option value="PRISE_EN_COMPTE">Prises en compte</option><option value="RESOLUE">Résolues</option></select></label><div className="context-note"><Filter size={18} /><span>{bassins.length} bassin(s) exploré(s) · {counts.critical} critique(s).</span></div></div></Card>
      <div className="grid grid-2"><Card title={<span className="title-with-icon"><ShieldAlert size={16} /> Alertes critiques</span>}><strong className="big-stat danger-text">{counts.critical}</strong><span className="muted">Exigent une vérification immédiate.</span></Card><Card title={<span className="title-with-icon"><CircleDotDashed size={16} /> À traiter</span>}><strong className="big-stat">{counts.pending}</strong><span className="muted">Alertes encore ouvertes.</span></Card></div>
      <Card title="File de traitement">{loading ? <LoadingBlock rows={7} /> : alertes.length === 0 ? <EmptyState title="Aucune alerte pour ce filtre" hint="L’état de votre élevage est nominal ou les alertes ont été traitées." /> : <div className="alert-list">{alertes.map((alert) => <article key={alert.id_alerte} className="alert-row"><div className={`alert-severity severity-${alert.gravite.toLowerCase()}`} /><div className="alert-body"><div className="alert-meta"><Badge variant={graviteVariant(alert.gravite)}>{alert.gravite}</Badge><Badge variant={alert.statut === 'RESOLUE' ? 'success' : alert.statut === 'PRISE_EN_COMPTE' ? 'info' : 'warning'}>{alert.statut}</Badge><span>{alert.bassinNom} · {formatDateTime(alert.date_creation)}</span></div><strong>{alert.titre}</strong><p>{alert.message}</p>{alert.valeur_detectee != null && <span className="dim">Valeur détectée : {alert.valeur_detectee}</span>}</div><div className="alert-actions">{alert.statut === 'OUVERTE' && <Button className="btn-sm" variant="ghost" disabled={busy === alert.id_alerte} onClick={() => void setAlertStatus(alert, 'PRISE_EN_COMPTE')}>Prendre en compte</Button>}{alert.statut !== 'RESOLUE' && <Button className="btn-sm" disabled={busy === alert.id_alerte} onClick={() => void setAlertStatus(alert, 'RESOLUE')}><CheckCircle2 size={14} /> Résoudre</Button>}</div></article>)}</div>}</Card>
    </div>
  )
}
