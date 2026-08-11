import { useCallback, useEffect, useMemo, useState } from 'react'
import { CheckCircle2, FlaskConical, History, RefreshCw, Sparkles } from 'lucide-react'
import { bassinApi, exploitationApi, referentielApi } from '../api/services'
import { getErrorMessage } from '../api/client'
import type { Bassin, ConfigurationBassin, Espece, ExploitationWithRole, HistoriqueConfiguration } from '../types/api'
import { Badge, Button, Card, EmptyState, LoadingBlock, PageHeader } from '../components/ui'
import { formatDateTime, formatNumber } from '../lib/format'

export function BasinConfigurationPage() {
  const [exploitations, setExploitations] = useState<ExploitationWithRole[]>([])
  const [bassins, setBassins] = useState<Bassin[]>([])
  const [species, setSpecies] = useState<Espece[]>([])
  const [idExploitation, setIdExploitation] = useState<number | null>(null)
  const [idBassin, setIdBassin] = useState<number | null>(null)
  const [idEspece, setIdEspece] = useState<number | null>(null)
  const [configuration, setConfiguration] = useState<ConfigurationBassin | null>(null)
  const [history, setHistory] = useState<HistoriqueConfiguration[]>([])
  const [motif, setMotif] = useState('')
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  const selectedBassin = useMemo(() => bassins.find((item) => item.id_bassin === idBassin), [bassins, idBassin])

  const loadConfiguration = useCallback(async (basinId: number | null) => {
    if (!basinId) { setConfiguration(null); setHistory([]); return }
    const [configResult, historyResult] = await Promise.all([
      referentielApi.latestConfiguration(basinId).catch(() => null),
      referentielApi.configurationHistory(basinId).catch(() => []),
    ])
    setConfiguration(configResult)
    setHistory(historyResult)
  }, [])

  const load = useCallback(async (nextExploitation?: number | null, nextBassin?: number | null) => {
    setLoading(true)
    try {
      const [exps, speciesList] = await Promise.all([exploitationApi.listMine(), referentielApi.species()])
      const expId = nextExploitation ?? idExploitation ?? exps[0]?.id_exploitation ?? null
      const basinList = expId ? await bassinApi.list(expId) : []
      const basinId = nextBassin ?? idBassin ?? basinList[0]?.id_bassin ?? null
      setExploitations(exps)
      setSpecies(speciesList)
      setIdExploitation(expId)
      setBassins(basinList)
      setIdBassin(basinId)
      const basin = basinList.find((item) => item.id_bassin === basinId)
      setIdEspece(basin?.id_espece ?? speciesList[0]?.id_espece ?? null)
      await loadConfiguration(basinId)
      setError('')
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }, [idBassin, idExploitation, loadConfiguration])

  useEffect(() => { void load() }, [load])

  async function generate() {
    if (!idBassin || !idEspece) return
    setSaving(true)
    setMessage('')
    try {
      const generated = await referentielApi.generateConfiguration(idBassin, { id_espece: idEspece, motif: motif || undefined })
      setConfiguration(generated)
      setMotif('')
      await loadConfiguration(idBassin)
      setMessage('Configuration brouillon générée. Vérifiez les objectifs, puis validez et activez la version avant l’installation.')
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  async function transition(action: 'validate' | 'activate') {
    if (!idBassin || !configuration) return
    setSaving(true)
    setMessage('')
    try {
      const result = action === 'validate'
        ? await referentielApi.validateConfiguration(idBassin, configuration.id_configuration_bassin, motif || undefined)
        : await referentielApi.activateConfiguration(idBassin, configuration.id_configuration_bassin, motif || undefined)
      setConfiguration(result)
      setMessage(action === 'validate' ? 'Configuration validée. Elle peut maintenant être activée.' : 'Configuration activée. Le bassin est prêt pour l’installation IoT.')
      await loadConfiguration(idBassin)
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="page">
      <PageHeader title="Configuration biologique du bassin" subtitle="Choisissez une espèce, générez la configuration de référence, puis adaptez-la selon votre contexte d’élevage." actions={<Button variant="ghost" onClick={() => void load(idExploitation, idBassin)}><RefreshCw size={16} /> Actualiser</Button>} />
      {error && <p className="error-text">{error}</p>}
      {message && <div className="success-banner"><CheckCircle2 size={18} />{message}</div>}
      <Card title="1. Sélectionner le contexte">
        <div className="configuration-selector">
          <label className="field"><span className="label">Exploitation</span><select className="input" value={idExploitation ?? ''} onChange={(event) => void load(Number(event.target.value), null)}>{exploitations.map((item) => <option key={item.id_exploitation} value={item.id_exploitation}>{item.nom}</option>)}</select></label>
          <label className="field"><span className="label">Bassin</span><select className="input" value={idBassin ?? ''} onChange={(event) => void load(idExploitation, Number(event.target.value))}>{bassins.map((item) => <option key={item.id_bassin} value={item.id_bassin}>{item.nom}</option>)}</select></label>
          <label className="field"><span className="label">Espèce élevée</span><select className="input" value={idEspece ?? ''} onChange={(event) => setIdEspece(Number(event.target.value))}>{species.map((item) => <option key={item.id_espece} value={item.id_espece}>{item.nom_commun} · {item.nom_scientifique}</option>)}</select></label>
        </div>
      </Card>
      {loading ? <Card><LoadingBlock rows={6} /></Card> : <>
        <Card title={<span className="title-with-icon"><FlaskConical size={16} /> 2. Générer depuis le référentiel</span>}>
          <div className="configuration-generator"><div><strong>{selectedBassin?.nom || 'Bassin'}</strong><p>La génération crée une nouvelle version. Les seuils de surveillance utilisés par les stations et le moteur IBT sont synchronisés automatiquement.</p></div><label className="field"><span className="label">Motif ou contexte d’élevage (facultatif)</span><input className="input" value={motif} onChange={(event) => setMotif(event.target.value)} placeholder="Ex. Première mise en charge, ajustement saisonnier…" /></label><Button onClick={() => void generate()} loading={saving} disabled={!idBassin || !idEspece}><Sparkles size={16} /> Générer la configuration</Button></div>
        </Card>
        <div className="grid grid-12">
          <Card className="span-8" title="Configuration du bassin">
            {!configuration ? <EmptyState title="Aucune configuration versionnée" hint="Sélectionnez une espèce puis générez les paramètres initiaux pour ce bassin." /> : <>
              <div className="configuration-meta">
                <Badge variant={configuration.statut === 'ACTIVE' ? 'success' : configuration.statut === 'VALIDATED' ? 'info' : 'warning'}>Version {configuration.version} · {configuration.statut}</Badge>
                <Badge variant="info">{configuration.origine}</Badge>
                <span>{configuration.statut === 'ACTIVE' ? `Activée le ${formatDateTime(configuration.date_activation)}` : 'Les seuils opérationnels ne seront appliqués qu’après activation.'}</span>
                {configuration.statut === 'DRAFT' && <Button className="btn-sm" onClick={() => void transition('validate')} loading={saving}>Valider la configuration</Button>}
                {configuration.statut === 'VALIDATED' && <Button className="btn-sm" onClick={() => void transition('activate')} loading={saving}>Activer et préparer l’installation</Button>}
              </div>
              <div className="configuration-table">{configuration.parametres.map((item) => <div key={item.id_configuration_bassin_parametre}><strong>{item.type_parametre?.libelle || 'Paramètre configuré'}</strong><span>Objectif : {formatNumber(item.optimum_min)} – {formatNumber(item.optimum_max)} {item.unite}</span><span>Avertissement : {formatNumber(item.avertissement_min)} – {formatNumber(item.avertissement_max)}</span><span>Critique : {formatNumber(item.critique_min)} – {formatNumber(item.critique_max)}</span></div>)}</div>
            </>}
          </Card>
          <Card className="span-4" title={<span className="title-with-icon"><History size={16} /> Historique</span>}>
            {history.length === 0 ? <EmptyState title="Aucune version" /> : <div className="configuration-history">{history.slice(0, 6).map((item) => <div key={item.id_historique_configuration}><strong>{item.action === 'CONFIGURATION_GENERATED' ? 'Configuration générée' : 'Configuration personnalisée'}</strong><span>{formatDateTime(item.date_creation)}</span><small>{item.motif || 'Sans motif renseigné'}</small></div>)}</div>}
          </Card>
        </div>
      </>}
    </div>
  )
}
