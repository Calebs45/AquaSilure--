import { useCallback, useEffect, useState } from 'react'
import { ClipboardCheck, Plus, Utensils } from 'lucide-react'
import { bassinApi, exploitationApi, nourrissageApi, stationApi } from '../api/services'
import { getErrorMessage } from '../api/client'
import type { Bassin, ExploitationWithRole, Nourrissage, StationMetier } from '../types/api'
import { Badge, Button, Card, EmptyState, LoadingBlock, PageHeader } from '../components/ui'
import { formatDateTime, formatNumber } from '../lib/format'

export function FeedingsPage() {
  const [exploitations, setExploitations] = useState<ExploitationWithRole[]>([])
  const [bassins, setBassins] = useState<Bassin[]>([])
  const [stations, setStations] = useState<StationMetier[]>([])
  const [idExploitation, setIdExploitation] = useState<number | null>(null)
  const [idBassin, setIdBassin] = useState<number | null>(null)
  const [items, setItems] = useState<Nourrissage[]>([])
  const [showForm, setShowForm] = useState(false)
  const [form, setForm] = useState({ quantite_g: '', mode: 'MANUEL', id_station: '', date_prevue: '' })
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  const load = useCallback(async (nextExp?: number | null, nextBassin?: number | null) => {
    setLoading(true)
    try {
      const exps = await exploitationApi.listMine()
      const expId = nextExp ?? idExploitation ?? exps[0]?.id_exploitation ?? null
      const basinList = expId ? await bassinApi.list(expId) : []
      const basinId = nextBassin ?? idBassin ?? basinList[0]?.id_bassin ?? null
      const [feedingList, stationList] = basinId ? await Promise.all([nourrissageApi.list(basinId), stationApi.listByBassin(basinId)]) : [[], []]
      setExploitations(exps); setIdExploitation(expId); setBassins(basinList); setIdBassin(basinId); setItems(feedingList); setStations(stationList); setError('')
    } catch (err) { setError(getErrorMessage(err)) } finally { setLoading(false) }
  }, [idBassin, idExploitation])

  useEffect(() => { void load() }, [load])

  async function create(event: React.FormEvent) {
    event.preventDefault()
    if (!idBassin || !form.quantite_g) return
    setSaving(true)
    try {
      await nourrissageApi.create({
        id_bassin: idBassin,
        quantite_g: Number(form.quantite_g),
        mode: form.mode,
        id_station: form.id_station ? Number(form.id_station) : undefined,
        date_prevue: form.date_prevue ? new Date(form.date_prevue).toISOString() : undefined,
      })
      setForm({ quantite_g: '', mode: 'MANUEL', id_station: '', date_prevue: '' })
      setShowForm(false)
      await load(idExploitation, idBassin)
    } catch (err) { setError(getErrorMessage(err)) } finally { setSaving(false) }
  }

  async function markDone(item: Nourrissage) {
    try {
      await nourrissageApi.update(item.id_nourrissage, { statut: 'TERMINE', date_fin: new Date().toISOString() })
      await load(idExploitation, idBassin)
    } catch (err) { setError(getErrorMessage(err)) }
  }

  return (
    <div className="page">
      <PageHeader title="Nourrissages" subtitle="Planifiez, enregistrez et tracez l’alimentation de chaque bassin." actions={<Button onClick={() => setShowForm((value) => !value)}><Plus size={16} /> Nouveau nourrissage</Button>} />
      {error && <p className="error-text">{error}</p>}
      <Card title="Bassin concerné"><div className="selector-grid"><label className="field"><span className="label">Exploitation</span><select className="input" value={idExploitation ?? ''} onChange={(event) => void load(Number(event.target.value), null)}>{exploitations.map((exp) => <option key={exp.id_exploitation} value={exp.id_exploitation}>{exp.nom}</option>)}</select></label><label className="field"><span className="label">Bassin</span><select className="input" value={idBassin ?? ''} onChange={(event) => void load(idExploitation, Number(event.target.value))}>{bassins.map((bassin) => <option key={bassin.id_bassin} value={bassin.id_bassin}>{bassin.nom}</option>)}</select></label><div className="context-note"><Utensils size={18} /><span>{items.filter((item) => item.statut === 'EN_ATTENTE').length} nourrissage(s) en attente.</span></div></div></Card>
      {showForm && <Card title="Planifier un nourrissage"><form className="form-grid form-grid-4" onSubmit={create}><label className="field"><span className="label">Quantité (g)</span><input className="input" type="number" min="1" value={form.quantite_g} onChange={(event) => setForm({ ...form, quantite_g: event.target.value })} required /></label><label className="field"><span className="label">Mode</span><select className="input" value={form.mode} onChange={(event) => setForm({ ...form, mode: event.target.value })}><option value="MANUEL">Manuel</option><option value="AUTOMATIQUE">Automatique</option></select></label><label className="field"><span className="label">Station (optionnelle)</span><select className="input" value={form.id_station} onChange={(event) => setForm({ ...form, id_station: event.target.value })}><option value="">Aucune station</option>{stations.map((station) => <option key={station.id_station} value={station.id_station}>{station.nom}</option>)}</select></label><label className="field"><span className="label">Date prévue</span><input className="input" type="datetime-local" value={form.date_prevue} onChange={(event) => setForm({ ...form, date_prevue: event.target.value })} /></label><div className="form-action"><Button type="submit" loading={saving}>Enregistrer</Button></div></form></Card>}
      <Card title={<span className="title-with-icon"><ClipboardCheck size={16} /> Historique du bassin</span>}>
        {loading ? <LoadingBlock rows={6} /> : items.length === 0 ? <EmptyState title="Aucun nourrissage" hint="Créez le premier enregistrement pour ce bassin." /> : <div className="data-list">{items.map((item) => <article className="data-row" key={item.id_nourrissage}><div><strong>{formatNumber(item.quantite_g, 0)} g · {item.mode}</strong><span>Prévu : {formatDateTime(item.date_prevue)} · enregistré : {formatDateTime(item.date_creation)}</span></div><Badge variant={item.statut === 'TERMINE' ? 'success' : item.statut === 'ANNULE' ? 'danger' : 'warning'}>{item.statut}</Badge>{item.statut === 'EN_ATTENTE' && <Button className="btn-sm" variant="ghost" onClick={() => void markDone(item)}>Marquer terminé</Button>}</article>)}</div>}
      </Card>
    </div>
  )
}
