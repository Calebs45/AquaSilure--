import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link, Navigate, useParams } from 'react-router-dom'
import { KeyRound, Cpu, RotateCw, Save, ScrollText, Settings2, Wrench } from 'lucide-react'
import { techApi } from '../api/services'
import { getErrorMessage } from '../api/client'
import { useAuth } from '../hooks/useAuth'
import type { TechCapteur, TechStation } from '../types/api'
import { Badge, Button, Card, EmptyState, LoadingBlock, PageHeader } from '../components/ui'
import { formatDateTime, formatRelative } from '../lib/format'

type Tab = 'station' | 'capteurs' | 'journaux'

export function TechStationDetailPage() {
  const { id } = useParams()
  const idStation = Number(id)
  const { isTechnicien, loading: authLoading } = useAuth()
  const [station, setStation] = useState<TechStation | null>(null)
  const [logs, setLogs] = useState<Array<{ id_journal: number; niveau: string; type_evenement: string; message: string; date_creation: string }>>([])
  const [tab, setTab] = useState<Tab>('station')
  const [selectedSensorId, setSelectedSensorId] = useState<number | null>(null)
  const [stationForm, setStationForm] = useState({ nom: '', statut: '', version_firmware: '' })
  const [sensorForm, setSensorForm] = useState({ modele: '', gpio: '', statut: '', unite: '' })
  const [apiKey, setApiKey] = useState('')
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  const selectedSensor = useMemo(() => station?.capteurs.find((sensor) => sensor.id_capteur === selectedSensorId) ?? null, [station, selectedSensorId])

  const load = useCallback(async () => {
    if (!idStation) return
    setLoading(true)
    try {
      const [stationData, logData] = await Promise.all([techApi.station(idStation), techApi.logs(idStation)])
      setStation(stationData); setLogs(logData)
      setStationForm({ nom: stationData.nom, statut: stationData.statut, version_firmware: stationData.version_firmware || '' })
      setSelectedSensorId((current) => current ?? stationData.capteurs[0]?.id_capteur ?? null)
      setError('')
    } catch (err) { setError(getErrorMessage(err)) } finally { setLoading(false) }
  }, [idStation])

  useEffect(() => { if (!authLoading && isTechnicien) void load() }, [authLoading, isTechnicien, load])
  useEffect(() => { if (selectedSensor) setSensorForm({ modele: selectedSensor.modele || '', gpio: selectedSensor.gpio || '', statut: selectedSensor.statut, unite: selectedSensor.unite }) }, [selectedSensor])

  if (!authLoading && !isTechnicien) return <Navigate to="/" replace />
  if (loading) return <div className="page"><PageHeader title="Station technique" /><Card><LoadingBlock rows={7} /></Card></div>
  if (!station) return <div className="page"><PageHeader title="Station technique" /><Card><p className="error-text">{error || 'Station introuvable.'}</p></Card></div>

  async function updateStation(event: React.FormEvent) {
    event.preventDefault(); setSaving(true); setMessage('')
    try { await techApi.updateStation(idStation, stationForm); setMessage('Configuration station enregistrée.'); await load() } catch (err) { setError(getErrorMessage(err)) } finally { setSaving(false) }
  }

  async function rotateKey() {
    if (!window.confirm('Régénérer la clé API ? La station devra recevoir la nouvelle clé.')) return
    setSaving(true); setMessage('')
    try { const result = await techApi.rotateKey(idStation); setApiKey(result.api_key); setMessage('Nouvelle clé générée. Copiez-la maintenant : elle ne sera plus affichée.'); await load() } catch (err) { setError(getErrorMessage(err)) } finally { setSaving(false) }
  }

  async function updateSensor(event: React.FormEvent) {
    event.preventDefault(); if (!selectedSensor) return
    setSaving(true); setMessage('')
    try { await techApi.updateSensor(selectedSensor.id_capteur, sensorForm); setMessage(`Capteur ${selectedSensor.code_capteur} mis à jour.`); await load() } catch (err) { setError(getErrorMessage(err)) } finally { setSaving(false) }
  }

  async function calibrateSensor(sensor: TechCapteur) {
    setSaving(true); setMessage('')
    try { await techApi.calibrateSensor(sensor.id_capteur); setMessage(`Calibration rapide enregistrée pour ${sensor.code_capteur}.`); await load() } catch (err) { setError(getErrorMessage(err)) } finally { setSaving(false) }
  }

  return (
    <div className="page">
      <PageHeader title={station.nom} subtitle={<span className="header-breadcrumb">Parc IoT · <Link to="/tech">stations</Link> · <span className="mono">{station.identifiant_station}</span> · dernière activité {formatRelative(station.derniere_activite)}</span>} actions={<Button variant="ghost" onClick={() => void load()}><RotateCw size={16} /> Actualiser</Button>} />
      {error && <p className="error-text">{error}</p>}{message && <p className="success-text">{message}</p>}
      {apiKey && <Card title={<span className="title-with-icon"><KeyRound size={16} /> Nouvelle clé API</span>}><div className="key-disclosure"><code>{apiKey}</code><Button className="btn-sm" onClick={() => navigator.clipboard?.writeText(apiKey)}>Copier</Button><Button className="btn-sm" variant="ghost" onClick={() => setApiKey('')}>Masquer</Button></div></Card>}
      <div className="tab-list" role="tablist" aria-label="Sections station"><button type="button" className={tab === 'station' ? 'active' : ''} onClick={() => setTab('station')}><Settings2 size={15} /> Station</button><button type="button" className={tab === 'capteurs' ? 'active' : ''} onClick={() => setTab('capteurs')}><Cpu size={15} /> Capteurs ({station.capteurs.length})</button><button type="button" className={tab === 'journaux' ? 'active' : ''} onClick={() => setTab('journaux')}><ScrollText size={15} /> Journaux</button></div>
      {tab === 'station' && <div className="grid grid-12"><Card className="span-7" title="Configuration technique"><form className="form-grid form-grid-2" onSubmit={updateStation}><label className="field"><span className="label">Nom d’affichage</span><input className="input" value={stationForm.nom} onChange={(event) => setStationForm({ ...stationForm, nom: event.target.value })} required /></label><label className="field"><span className="label">Firmware</span><input className="input" value={stationForm.version_firmware} onChange={(event) => setStationForm({ ...stationForm, version_firmware: event.target.value })} placeholder="Ex. 1.3.0" /></label><label className="field"><span className="label">Statut</span><select className="input" value={stationForm.statut} onChange={(event) => setStationForm({ ...stationForm, statut: event.target.value })}>{['EN_LIGNE', 'HORS_LIGNE', 'MAINTENANCE', 'DESACTIVEE'].map((item) => <option key={item} value={item}>{item}</option>)}</select></label><div className="form-action"><Button type="submit" loading={saving}><Save size={16} /> Enregistrer</Button></div></form></Card><Card className="span-5" title="Identité matérielle"><div className="tech-definition-list"><span>Numéro de série<strong>{station.numero_serie || '—'}</strong></span><span>Adresse MAC<strong className="mono">{station.adresse_mac || '—'}</strong></span><span>RSSI<strong>{station.rssi_wifi != null ? `${station.rssi_wifi} dBm` : '—'}</strong></span><span>Installée le<strong>{station.date_installation || '—'}</strong></span></div><div className="soft-divider" /><Button variant="danger" onClick={() => void rotateKey()} loading={saving}><KeyRound size={16} /> Régénérer la clé API</Button></Card></div>}
      {tab === 'capteurs' && <div className="grid grid-12"><Card className="span-7" title="Capteurs matériels">{station.capteurs.length === 0 ? <EmptyState title="Aucun capteur déclaré" /> : <div className="sensor-list">{station.capteurs.map((sensor) => <button type="button" className={`sensor-row ${sensor.id_capteur === selectedSensorId ? 'selected' : ''}`} key={sensor.id_capteur} onClick={() => setSelectedSensorId(sensor.id_capteur)}><span className="sensor-code">{sensor.code_capteur}</span><span>{sensor.type_capteur.replaceAll('_', ' ')}</span><Badge variant={sensor.statut === 'ACTIF' ? 'success' : 'warning'}>{sensor.statut}</Badge><span className="dim">Cal. {formatDateTime(sensor.date_calibrage)}</span></button>)}</div>}</Card><Card className="span-5" title={selectedSensor ? `Configurer ${selectedSensor.code_capteur}` : 'Configurer un capteur'}>{selectedSensor ? <form onSubmit={updateSensor}><label className="field"><span className="label">Modèle</span><input className="input" value={sensorForm.modele} onChange={(event) => setSensorForm({ ...sensorForm, modele: event.target.value })} /></label><label className="field"><span className="label">GPIO</span><input className="input mono" value={sensorForm.gpio} onChange={(event) => setSensorForm({ ...sensorForm, gpio: event.target.value })} /></label><div className="form-grid form-grid-2"><label className="field"><span className="label">Statut</span><select className="input" value={sensorForm.statut} onChange={(event) => setSensorForm({ ...sensorForm, statut: event.target.value })}>{['ACTIF', 'DEFAILLANT', 'MAINTENANCE', 'DESACTIVE'].map((item) => <option key={item} value={item}>{item}</option>)}</select></label><label className="field"><span className="label">Unité</span><input className="input" value={sensorForm.unite} onChange={(event) => setSensorForm({ ...sensorForm, unite: event.target.value })} /></label></div><div className="tech-form-actions"><Button type="submit" loading={saving}><Save size={16} /> Enregistrer</Button><Button variant="ghost" type="button" loading={saving} onClick={() => void calibrateSensor(selectedSensor)}><Wrench size={16} /> Calibrer maintenant</Button></div></form> : <EmptyState title="Sélectionnez un capteur" />}</Card></div>}
      {tab === 'journaux' && <Card title="Journaux techniques">{logs.length === 0 ? <EmptyState title="Aucun journal technique" /> : <table className="table"><thead><tr><th>Date</th><th>Niveau</th><th>Événement</th><th>Message</th></tr></thead><tbody>{logs.map((entry) => <tr key={entry.id_journal}><td className="dim">{formatDateTime(entry.date_creation)}</td><td><Badge variant={entry.niveau === 'ERREUR' || entry.niveau === 'CRITIQUE' ? 'danger' : entry.niveau === 'AVERTISSEMENT' ? 'warning' : 'muted'}>{entry.niveau}</Badge></td><td>{entry.type_evenement}</td><td>{entry.message}</td></tr>)}</tbody></table>}</Card>}
      <Link to={`/stations/${station.id_station}`} className="inline-link">Voir la supervision métier de cette station →</Link>
    </div>
  )
}
