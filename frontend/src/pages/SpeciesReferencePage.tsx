import { useCallback, useEffect, useMemo, useState } from 'react'
import { BookOpenCheck, FlaskConical, RefreshCw } from 'lucide-react'
import { referentielApi } from '../api/services'
import { getErrorMessage } from '../api/client'
import type { Espece, ParametreReference } from '../types/api'
import { Badge, Button, Card, EmptyState, LoadingBlock, PageHeader } from '../components/ui'
import { formatNumber } from '../lib/format'

export function SpeciesReferencePage() {
  const [species, setSpecies] = useState<Espece[]>([])
  const [idEspece, setIdEspece] = useState<number | null>(null)
  const [references, setReferences] = useState<ParametreReference[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const selected = useMemo(() => species.find((item) => item.id_espece === idEspece), [species, idEspece])

  const load = useCallback(async (nextId?: number | null) => {
    setLoading(true)
    try {
      const list = await referentielApi.species()
      const activeId = nextId ?? idEspece ?? list[0]?.id_espece ?? null
      setSpecies(list)
      setIdEspece(activeId)
      setReferences(activeId ? await referentielApi.references(activeId) : [])
      setError('')
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }, [idEspece])

  useEffect(() => { void load() }, [load])

  return (
    <div className="page">
      <PageHeader title="Référentiel biologique" subtitle="Consultez les espèces et les plages de référence utilisées pour préparer les configurations de bassin." actions={<Button variant="ghost" onClick={() => void load(idEspece)}><RefreshCw size={16} /> Actualiser</Button>} />
      {error && <p className="error-text">{error}</p>}
      <Card title="Espèce de référence">
        <div className="species-selector"><label className="field"><span className="label">Espèce</span><select className="input" value={idEspece ?? ''} onChange={(event) => void load(Number(event.target.value))}>{species.map((item) => <option key={item.id_espece} value={item.id_espece}>{item.nom_commun} · {item.nom_scientifique}</option>)}</select></label>{selected && <div className="species-summary"><FlaskConical size={20} /><div><strong>{selected.nom_scientifique}</strong><span>{selected.famille || 'Famille non renseignée'} · {selected.nom_commun}</span></div></div>}</div>
      </Card>
      <Card title={<span className="title-with-icon"><BookOpenCheck size={16} /> Paramètres de référence</span>}>
        {loading ? <LoadingBlock rows={7} /> : references.length === 0 ? <EmptyState title="Aucun paramètre de référence" hint="Le référentiel doit être initialisé par l’équipe AquaSilure." /> : <div className="reference-grid">{references.map((item) => <article key={item.id_parametre_reference} className="reference-card"><div><strong>{item.type_parametre?.libelle || 'Paramètre'}</strong><Badge variant="info">Référence v{item.version}</Badge></div><span className="reference-unit">{item.unite}</span><div className="reference-range"><span>Plage</span><b>{formatNumber(item.minimum)} – {formatNumber(item.maximum)}</b></div><div className="reference-range emphasis"><span>Optimum</span><b>{formatNumber(item.optimum_min)} – {formatNumber(item.optimum_max)}</b></div><small>Avertissement : {formatNumber(item.avertissement_min)} – {formatNumber(item.avertissement_max)} · Critique : {formatNumber(item.critique_min)} – {formatNumber(item.critique_max)}</small></article>)}</div>}
      </Card>
    </div>
  )
}
