import { useCallback, useEffect, useMemo, useState } from 'react'
import type { FormEvent } from 'react'
import { Navigate, Link } from 'react-router-dom'
import { CheckCircle2, ClipboardPenLine, RefreshCw, Wrench } from 'lucide-react'
import { maintenanceApi, techApi } from '../api/services'
import { getErrorMessage } from '../api/client'
import { useAuth } from '../hooks/useAuth'
import type { TechStation } from '../types/api'
import { Badge, Button, Card, EmptyState, LoadingBlock, PageHeader } from '../components/ui'
import { formatRelative } from '../lib/format'

export function TechMaintenancePage() {
  const { isTechnicien, loading: authLoading } = useAuth()
  const [stations, setStations] = useState<TechStation[]>([])
  const [idStation, setIdStation] = useState<number | null>(null)
  const [idCapteur, setIdCapteur] = useState<number | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [okMsg, setOkMsg] = useState('')
  const [busy, setBusy] = useState(false)
  const [calib, setCalib] = useState({ methode: 'Solutions tampon', resultat: 'OK', notes: '', date_prochaine: '' })
  const [interv, setInterv] = useState({ type_intervention: 'DIAGNOSTIC', titre: '', compte_rendu: '', pieces_remplacees: '' })

  const selectedStation = useMemo(() => stations.find((station) => station.id_station === idStation), [stations, idStation])
  const selectedCapteur = useMemo(() => selectedStation?.capteurs.find((sensor) => sensor.id_capteur === idCapteur), [selectedStation, idCapteur])

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const list = await techApi.stations()
      setStations(list)
      setIdStation((current) => current ?? list[0]?.id_station ?? null)
      setError('')
    } catch (err) { setError(getErrorMessage(err)) } finally { setLoading(false) }
  }, [])

  useEffect(() => { if (!authLoading && isTechnicien) void load() }, [authLoading, isTechnicien, load])
  useEffect(() => { setIdCapteur(selectedStation?.capteurs[0]?.id_capteur ?? null) }, [idStation, selectedStation?.capteurs])

  if (!authLoading && !isTechnicien) return <Navigate to="/" replace />

  async function submitCalib(event: FormEvent) {
    event.preventDefault()
    if (!idCapteur) return
    setBusy(true); setOkMsg('')
    try {
      await maintenanceApi.createCalibration(idCapteur, { ...calib, date_prochaine: calib.date_prochaine ? new Date(calib.date_prochaine).toISOString() : undefined })
      setOkMsg(`Calibration enregistrée pour ${selectedCapteur?.code_capteur || 'le capteur sélectionné'}.`)
      setCalib((current) => ({ ...current, notes: '' }))
      await load()
    } catch (err) { setError(getErrorMessage(err)) } finally { setBusy(false) }
  }

  async function submitInterv(event: FormEvent) {
    event.preventDefault()
    if (!idStation) return
    setBusy(true); setOkMsg('')
    try {
      await maintenanceApi.createIntervention({
        ...interv,
        compte_rendu: interv.compte_rendu || undefined,
        pieces_remplacees: interv.pieces_remplacees || undefined,
        id_station: idStation,
        id_capteur: idCapteur ?? undefined,
        id_bassin: selectedStation?.id_bassin,
      })
      setOkMsg('Intervention déclarée avec succès.')
      setInterv((current) => ({ ...current, titre: '', compte_rendu: '', pieces_remplacees: '' }))
      await load()
    } catch (err) { setError(getErrorMessage(err)) } finally { setBusy(false) }
  }

  return (
    <div className="page">
      <PageHeader title="Maintenance technique" subtitle="Calibrations et interventions rattachées aux équipements réels, sans saisie d’identifiants." actions={<Button variant="ghost" onClick={() => void load()}><RefreshCw size={16} /> Actualiser le parc</Button>} />
      {error && <p className="error-text">{error}</p>}
      {okMsg && <div className="success-banner"><CheckCircle2 size={18} /><strong>{okMsg}</strong></div>}
      {loading ? <Card><LoadingBlock rows={6} /></Card> : <>
        <Card title="Équipement concerné"><div className="selector-grid"><label className="field"><span className="label">Station IoT</span><select className="input" value={idStation ?? ''} onChange={(event) => setIdStation(Number(event.target.value))}>{stations.map((station) => <option key={station.id_station} value={station.id_station}>{station.nom} · {station.identifiant_station}</option>)}</select></label><label className="field"><span className="label">Capteur</span><select className="input" value={idCapteur ?? ''} onChange={(event) => setIdCapteur(Number(event.target.value))} disabled={!selectedStation?.capteurs.length}>{selectedStation?.capteurs.map((sensor) => <option key={sensor.id_capteur} value={sensor.id_capteur}>{sensor.code_capteur} · {sensor.type_capteur} · {sensor.statut}</option>)}</select></label><div className="context-note"><Wrench size={18} /><span>{selectedStation ? `${selectedStation.nom} · bassin associé` : 'Sélectionnez une station.'}</span></div></div></Card>
        <div className="grid grid-2">
          <Card title={<span className="title-with-icon"><ClipboardPenLine size={16} /> Enregistrer une calibration</span>}><form onSubmit={submitCalib}><label className="field"><span className="label">Méthode</span><input className="input" value={calib.methode} onChange={(event) => setCalib({ ...calib, methode: event.target.value })} /></label><div className="form-grid form-grid-2"><label className="field"><span className="label">Résultat</span><select className="input" value={calib.resultat} onChange={(event) => setCalib({ ...calib, resultat: event.target.value })}><option value="OK">OK</option><option value="PARTIEL">PARTIEL</option><option value="ECHEC">ÉCHEC</option></select></label><label className="field"><span className="label">Prochaine calibration</span><input className="input" type="datetime-local" value={calib.date_prochaine} onChange={(event) => setCalib({ ...calib, date_prochaine: event.target.value })} /></label></div><label className="field"><span className="label">Notes</span><textarea className="input" rows={3} value={calib.notes} onChange={(event) => setCalib({ ...calib, notes: event.target.value })} placeholder="Solutions utilisées, conditions, observations…" /></label><Button type="submit" loading={busy} disabled={!idCapteur}>Enregistrer la calibration</Button></form></Card>
          <Card title="Déclarer une intervention"><form onSubmit={submitInterv}><label className="field"><span className="label">Type d’intervention</span><select className="input" value={interv.type_intervention} onChange={(event) => setInterv({ ...interv, type_intervention: event.target.value })}>{['DIAGNOSTIC', 'INSTALLATION', 'CALIBRATION', 'NETTOYAGE', 'REMPLACEMENT', 'AUTRE'].map((item) => <option key={item} value={item}>{item}</option>)}</select></label><label className="field"><span className="label">Titre</span><input className="input" value={interv.titre} onChange={(event) => setInterv({ ...interv, titre: event.target.value })} placeholder="Ex. Contrôle du signal et nettoyage" required /></label><label className="field"><span className="label">Compte rendu</span><textarea className="input" rows={3} value={interv.compte_rendu} onChange={(event) => setInterv({ ...interv, compte_rendu: event.target.value })} /></label><label className="field"><span className="label">Pièces remplacées</span><input className="input" value={interv.pieces_remplacees} onChange={(event) => setInterv({ ...interv, pieces_remplacees: event.target.value })} placeholder="Optionnel" /></label><Button type="submit" loading={busy} disabled={!idStation}>Déclarer l’intervention</Button></form></Card>
        </div>
        <Card title="Parc stations — accès rapide">{stations.length === 0 ? <EmptyState title="Aucune station" hint="Le parc apparaît après l’appairage IoT." /> : <table className="table"><thead><tr><th>Station</th><th>Statut</th><th>Firmware</th><th>Activité</th><th>Capteurs</th><th /></tr></thead><tbody>{stations.map((station) => <tr key={station.id_station}><td><strong>{station.nom}</strong><div className="dim mono">{station.identifiant_station}</div></td><td><Badge variant={station.statut === 'EN_LIGNE' ? 'success' : 'warning'}>{station.statut}</Badge></td><td>{station.version_firmware || '—'}</td><td className="dim">{formatRelative(station.derniere_activite)}</td><td>{station.capteurs.length}</td><td><Link to={`/stations/${station.id_station}`} className="inline-link">Superviser</Link></td></tr>)}</tbody></table>}</Card>
      </>}
    </div>
  )
}
