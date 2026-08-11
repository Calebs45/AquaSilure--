import { useCallback, useEffect, useState } from 'react'
import { ArrowRight, Eye, SlidersHorizontal } from 'lucide-react'
import { Link } from 'react-router-dom'
import { bassinApi, exploitationApi, referentielApi } from '../api/services'
import { getErrorMessage } from '../api/client'
import type { Bassin, ConfigurationBassin, ExploitationWithRole, ParametreBassin } from '../types/api'
import { Badge, Card, EmptyState, LoadingBlock, PageHeader } from '../components/ui'
import { formatNumber } from '../lib/format'

export function BasinParametersPage() {
  const [exploitations, setExploitations] = useState<ExploitationWithRole[]>([])
  const [bassins, setBassins] = useState<Bassin[]>([])
  const [idExploitation, setIdExploitation] = useState<number | null>(null)
  const [idBassin, setIdBassin] = useState<number | null>(null)
  const [params, setParams] = useState<ParametreBassin[]>([])
  const [configuration, setConfiguration] = useState<ConfigurationBassin | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const load = useCallback(async (nextExp?: number | null, nextBassin?: number | null) => {
    setLoading(true)
    try {
      const exps = await exploitationApi.listMine()
      const expId = nextExp ?? idExploitation ?? exps[0]?.id_exploitation ?? null
      const basinList = expId ? await bassinApi.list(expId) : []
      const basinId = nextBassin ?? idBassin ?? basinList[0]?.id_bassin ?? null
      const [thresholds, config] = await Promise.all([
        basinId ? bassinApi.getParameters(basinId).catch(() => null) : null,
        basinId ? referentielApi.latestConfiguration(basinId).catch(() => null) : null,
      ])
      setExploitations(exps)
      setIdExploitation(expId)
      setBassins(basinList)
      setIdBassin(basinId)
      setParams(thresholds?.parametres || [])
      setConfiguration(config)
      setError('')
    } catch (err) { setError(getErrorMessage(err)) } finally { setLoading(false) }
  }, [idBassin, idExploitation])

  useEffect(() => { void load() }, [load])

  return (
    <div className="page">
      <PageHeader title="Seuils opérationnels" subtitle="Vue en lecture seule des seuils appliqués par AquaSilure. Toute modification passe par une nouvelle version de Configuration bassin." />
      {error && <p className="error-text">{error}</p>}
      <Card title="Contexte du bassin"><div className="selector-grid"><label className="field"><span className="label">Exploitation</span><select className="input" value={idExploitation ?? ''} onChange={(event) => void load(Number(event.target.value), null)}>{exploitations.map((exp) => <option key={exp.id_exploitation} value={exp.id_exploitation}>{exp.nom}</option>)}</select></label><label className="field"><span className="label">Bassin</span><select className="input" value={idBassin ?? ''} onChange={(event) => void load(idExploitation, Number(event.target.value))}>{bassins.map((bassin) => <option key={bassin.id_bassin} value={bassin.id_bassin}>{bassin.nom}</option>)}</select></label><div className="context-note"><SlidersHorizontal size={18} /><span>{configuration ? `Configuration v${configuration.version} · ${configuration.statut}` : 'Aucune configuration versionnée pour ce bassin.'}</span></div></div></Card>
      <Card title={<span className="title-with-icon"><Eye size={16} /> Seuils effectivement appliqués</span>} action={<Link className="btn btn-ghost" to="/configurations-bassin">Gérer la configuration <ArrowRight size={15} /></Link>}>
        {loading ? <LoadingBlock rows={7} /> : !configuration ? <EmptyState title="Configuration requise" hint="Créez, validez puis activez une configuration bassin avant de consulter les seuils opérationnels." /> : params.length === 0 ? <EmptyState title="Aucun seuil dérivé" hint="Activez la configuration pour synchroniser les seuils appliqués au moteur IBT." /> : <div className="operational-threshold-table">{params.map((item) => <article key={item.type_parametre}><div><strong>{item.type_parametre.replaceAll('_', ' ')}</strong><span>Unité : {item.unite}</span></div><div><span>Plage opérationnelle</span><b>{formatNumber(item.minimum)} – {formatNumber(item.maximum)} {item.unite}</b></div><Badge variant={item.est_actif ? 'success' : 'muted'}>{item.est_actif ? 'Appliqué' : 'Désactivé'}</Badge></article>)}</div>}
      </Card>
      <div className="read-only-note">Les seuils ne sont pas modifiables ici. Le propriétaire prépare une nouvelle version dans <strong>Configuration bassin</strong>, la valide, puis l’active. Le backend synchronise ensuite les seuils utilisés par l’IBT et les stations.</div>
    </div>
  )
}
