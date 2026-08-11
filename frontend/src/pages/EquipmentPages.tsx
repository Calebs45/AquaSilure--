import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { CircuitBoard, Cpu, Radio, Waves } from 'lucide-react'
import { bassinApi, exploitationApi, stationApi } from '../api/services'
import { getErrorMessage } from '../api/client'
import type { Bassin, ExploitationWithRole, StationMetier } from '../types/api'
import { Badge, Card, EmptyState, LoadingBlock, PageHeader } from '../components/ui'
import { formatNumber, formatRelative } from '../lib/format'

type Mode = 'stations' | 'capteurs'

function EquipmentPage({ mode }: { mode: Mode }) {
  const [exploitations, setExploitations] = useState<ExploitationWithRole[]>([])
  const [bassins, setBassins] = useState<Bassin[]>([])
  const [stations, setStations] = useState<StationMetier[]>([])
  const [idExploitation, setIdExploitation] = useState<number | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const load = useCallback(async (nextId?: number | null) => {
    setLoading(true)
    try {
      const exps = await exploitationApi.listMine()
      const activeId = nextId ?? idExploitation ?? exps[0]?.id_exploitation ?? null
      const basinList = activeId ? await bassinApi.list(activeId) : []
      const stationGroups = await Promise.all(basinList.map((bassin) => stationApi.listByBassin(bassin.id_bassin).catch(() => [])))
      setExploitations(exps)
      setIdExploitation(activeId)
      setBassins(basinList)
      setStations(stationGroups.flat())
      setError('')
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }, [idExploitation])

  useEffect(() => { void load() }, [load])

  const sensors = useMemo(() => stations.flatMap((station) => station.capteurs.map((sensor) => ({ ...sensor, station }))), [stations])
  const title = mode === 'stations' ? 'Stations IoT' : 'Capteurs'
  const subtitle = mode === 'stations'
    ? 'Visualisez les équipements connectés, leur dernière communication et les capteurs associés.'
    : 'Consultez les dernières valeurs reçues et ouvrez un capteur pour analyser son historique.'

  return (
    <div className="page">
      <PageHeader title={title} subtitle={subtitle} />
      {error && <p className="error-text">{error}</p>}
      <Card title="Exploitation active">
        <div className="equipment-filter">
          <label className="field"><span className="label">Exploitation</span><select className="input" value={idExploitation ?? ''} onChange={(event) => void load(Number(event.target.value))}>{exploitations.map((exp) => <option key={exp.id_exploitation} value={exp.id_exploitation}>{exp.nom}</option>)}</select></label>
          <div className="context-note"><Waves size={18} /><span>{bassins.length} bassin(s) · {stations.length} station(s) · {sensors.length} capteur(s)</span></div>
        </div>
      </Card>
      {loading ? <Card><LoadingBlock rows={7} /></Card> : mode === 'stations' ? (
        <div className="equipment-grid">{stations.length === 0 ? <Card><EmptyState title="Aucune station associée" hint="Appairez une station depuis le bassin concerné." /></Card> : stations.map((station) => <Link className="equipment-card" to={`/stations/${station.id_station}`} key={station.id_station}><div className="equipment-card-head"><span className="equipment-icon"><Radio size={18} /></span><Badge variant={station.en_ligne ? 'success' : 'warning'}>{station.statut}</Badge></div><strong>{station.nom}</strong><span className="mono">Dernière communication : {formatRelative(station.derniere_communication)}</span><div className="equipment-card-sensors">{station.capteurs.slice(0, 4).map((sensor) => <span key={sensor.id_capteur}><Cpu size={13} /> {sensor.libelle} · {formatNumber(sensor.derniere_valeur)} {sensor.unite}</span>)}</div></Link>)}</div>
      ) : (
        <Card title="Capteurs et dernières mesures">{sensors.length === 0 ? <EmptyState title="Aucun capteur disponible" hint="Les capteurs apparaissent après l’appairage et la découverte IoT." /> : <div className="sensor-catalog">{sensors.map((sensor) => <Link to={`/capteurs/${sensor.id_capteur}`} className="sensor-catalog-row" key={sensor.id_capteur}><span className="equipment-icon"><CircuitBoard size={17} /></span><span><strong>{sensor.libelle}</strong><small>{sensor.type_capteur.replaceAll('_', ' ')} · {sensor.station.nom}</small></span><Badge variant={sensor.statut === 'ACTIF' ? 'success' : 'warning'}>{sensor.statut}</Badge><span className="sensor-catalog-value">{formatNumber(sensor.derniere_valeur)} <small>{sensor.unite}</small></span><span className="dim">{formatRelative(sensor.date_derniere_mesure)}</span></Link>)}</div>}</Card>
      )}
    </div>
  )
}

export function StationsPage() { return <EquipmentPage mode="stations" /> }
export function SensorsPage() { return <EquipmentPage mode="capteurs" /> }
