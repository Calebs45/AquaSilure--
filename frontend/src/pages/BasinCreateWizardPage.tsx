import { useCallback, useEffect, useMemo, useState } from 'react'
import { CheckCircle2, ChevronLeft, ChevronRight, ClipboardCheck, Fish, FlaskConical, Waves } from 'lucide-react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { exploitationApi, referentielApi, siteApi, bassinApi } from '../api/services'
import { getErrorMessage } from '../api/client'
import type { Espece, ExploitationWithRole, ParametreReference, Site } from '../types/api'
import { Badge, Button, Card, EmptyState, LoadingBlock, PageHeader } from '../components/ui'
import { formatNumber } from '../lib/format'

const STEPS = ['Bassin', 'Espèce', 'Paramètres', 'Validation']

export function BasinCreateWizardPage() {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const requestedExploitation = Number(searchParams.get('exploitation')) || null
  const [step, setStep] = useState(0)
  const [exploitations, setExploitations] = useState<ExploitationWithRole[]>([])
  const [sites, setSites] = useState<Site[]>([])
  const [species, setSpecies] = useState<Espece[]>([])
  const [references, setReferences] = useState<ParametreReference[]>([])
  const [form, setForm] = useState({ id_exploitation: '', id_site: '', id_espece: '', nom: '', type_bassin: '', volume_m3: '', superficie_m2: '', profondeur_m: '', profondeur_max_m: '', date_mise_en_service: '', description: '' })
  const [confirmed, setConfirmed] = useState(false)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  const selectedSpecies = useMemo(() => species.find((item) => item.id_espece === Number(form.id_espece)), [species, form.id_espece])

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const [exps, speciesList] = await Promise.all([exploitationApi.listMine(), referentielApi.species()])
      setExploitations(exps)
      setSpecies(speciesList)
      setForm((current) => ({ ...current, id_exploitation: current.id_exploitation || String(requestedExploitation || exps[0]?.id_exploitation || ''), id_espece: current.id_espece || String(speciesList[0]?.id_espece || '') }))
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }, [requestedExploitation])

  useEffect(() => { void load() }, [load])

  useEffect(() => {
    if (!form.id_exploitation) return
    void siteApi.list(Number(form.id_exploitation)).then(setSites).catch(() => setSites([]))
  }, [form.id_exploitation])

  useEffect(() => {
    if (!form.id_espece) { setReferences([]); return }
    void referentielApi.references(Number(form.id_espece)).then(setReferences).catch(() => setReferences([]))
  }, [form.id_espece])

  function canContinue() {
    if (step === 0) return !!form.id_exploitation && !!form.nom.trim()
    if (step === 1) return !!form.id_espece
    if (step === 2) return references.length > 0
    return confirmed
  }

  async function createBasin() {
    setSaving(true)
    setError('')
    try {
      const bassin = await bassinApi.create({
        id_exploitation: Number(form.id_exploitation),
        id_site: form.id_site ? Number(form.id_site) : undefined,
        id_espece: Number(form.id_espece),
        nom: form.nom.trim(),
        type_bassin: form.type_bassin || undefined,
        volume_m3: form.volume_m3 ? Number(form.volume_m3) : undefined,
        superficie_m2: form.superficie_m2 ? Number(form.superficie_m2) : undefined,
        profondeur_m: form.profondeur_m ? Number(form.profondeur_m) : undefined,
        profondeur_max_m: form.profondeur_max_m ? Number(form.profondeur_max_m) : undefined,
        date_mise_en_service: form.date_mise_en_service || undefined,
        description: form.description || undefined,
        espece: selectedSpecies?.nom_scientifique || 'Clarias gariepinus',
      })
      const configuration = await referentielApi.generateConfiguration(bassin.id_bassin, { id_espece: Number(form.id_espece), motif: 'Configuration initiale créée par assistant bassin' })
      const validated = await referentielApi.validateConfiguration(bassin.id_bassin, configuration.id_configuration_bassin, 'Informations du bassin confirmées par le propriétaire')
      await referentielApi.activateConfiguration(bassin.id_bassin, validated.id_configuration_bassin, 'Bassin prêt pour installation technique')
      navigate(`/bassins/${bassin.id_bassin}`)
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="page">
      <PageHeader title="Créer un bassin" subtitle="Un bassin devient installable après le choix de l’espèce, la génération puis l’activation de sa configuration biologique." />
      <div className="wizard-steps">{STEPS.map((label, index) => <div key={label} className={index === step ? 'active' : index < step ? 'done' : ''}><span>{index < step ? <CheckCircle2 size={15} /> : index + 1}</span>{label}</div>)}</div>
      {error && <p className="error-text">{error}</p>}
      {loading ? <Card><LoadingBlock rows={6} /></Card> : <Card>
        {step === 0 && <div className="wizard-section"><div className="wizard-heading"><Waves size={20} /><div><h2>Informations du bassin</h2><p>Décrivez le bassin et son emplacement. Les informations inconnues peuvent être complétées plus tard.</p></div></div><div className="wizard-grid"><label className="field"><span className="label">Exploitation *</span><select className="input" value={form.id_exploitation} onChange={(event) => setForm({ ...form, id_exploitation: event.target.value, id_site: '' })}>{exploitations.map((item) => <option key={item.id_exploitation} value={item.id_exploitation}>{item.nom}</option>)}</select></label><label className="field"><span className="label">Site</span><select className="input" value={form.id_site} onChange={(event) => setForm({ ...form, id_site: event.target.value })}><option value="">Aucun site</option>{sites.map((item) => <option key={item.id_site} value={item.id_site}>{item.nom}</option>)}</select></label><label className="field"><span className="label">Nom du bassin *</span><input className="input" value={form.nom} onChange={(event) => setForm({ ...form, nom: event.target.value })} placeholder="Ex. Bassin A1" /></label><label className="field"><span className="label">Type de bassin</span><input className="input" value={form.type_bassin} onChange={(event) => setForm({ ...form, type_bassin: event.target.value })} placeholder="Ex. Béton, bâche, terre…" /></label><label className="field"><span className="label">Volume</span><div className="unit-input"><input className="input" type="number" min="0" value={form.volume_m3} onChange={(event) => setForm({ ...form, volume_m3: event.target.value })} /><span>m³</span></div></label><label className="field"><span className="label">Surface</span><div className="unit-input"><input className="input" type="number" min="0" value={form.superficie_m2} onChange={(event) => setForm({ ...form, superficie_m2: event.target.value })} /><span>m²</span></div></label><label className="field"><span className="label">Profondeur moyenne</span><div className="unit-input"><input className="input" type="number" min="0" step="0.1" value={form.profondeur_m} onChange={(event) => setForm({ ...form, profondeur_m: event.target.value })} /><span>m</span></div></label><label className="field"><span className="label">Profondeur maximale</span><div className="unit-input"><input className="input" type="number" min="0" step="0.1" value={form.profondeur_max_m} onChange={(event) => setForm({ ...form, profondeur_max_m: event.target.value })} /><span>m</span></div></label><label className="field"><span className="label">Date de mise en service</span><input className="input" type="date" value={form.date_mise_en_service} onChange={(event) => setForm({ ...form, date_mise_en_service: event.target.value })} /></label><label className="field wizard-full"><span className="label">Description</span><textarea className="input" rows={3} value={form.description} onChange={(event) => setForm({ ...form, description: event.target.value })} placeholder="Contexte, observations, particularités du bassin…" /></label></div></div>}
        {step === 1 && <div className="wizard-section"><div className="wizard-heading"><Fish size={20} /><div><h2>Choisir l’espèce élevée</h2><p>Les références biologiques de l’espèce serviront à préparer automatiquement la configuration du bassin.</p></div></div><div className="species-choice-grid">{species.map((item) => <button type="button" className={Number(form.id_espece) === item.id_espece ? 'selected' : ''} onClick={() => setForm({ ...form, id_espece: String(item.id_espece) })} key={item.id_espece}><Fish size={22} /><div><strong>{item.nom_commun}</strong><span>{item.nom_scientifique}</span><small>{item.famille || 'Famille non renseignée'}</small></div>{Number(form.id_espece) === item.id_espece && <Badge variant="success">Sélectionnée</Badge>}</button>)}</div></div>}
        {step === 2 && <div className="wizard-section"><div className="wizard-heading"><FlaskConical size={20} /><div><h2>Paramètres proposés</h2><p>Ces objectifs sont générés depuis l’espèce sélectionnée. Ils pourront être ajustés dans une version ultérieure de configuration.</p></div></div>{references.length === 0 ? <EmptyState title="Aucun paramètre de référence" hint="Le référentiel de cette espèce doit être initialisé avant de créer le bassin." /> : <div className="wizard-reference-table">{references.map((item) => <div key={item.id_parametre_reference}><strong>{item.type_parametre?.libelle || 'Paramètre'}</strong><span>Référence : {formatNumber(item.minimum)} – {formatNumber(item.maximum)} {item.unite}</span><span className="target">Objectif proposé : {formatNumber(item.optimum_min)} – {formatNumber(item.optimum_max)} {item.unite}</span><span>Avertissement : {formatNumber(item.avertissement_min)} – {formatNumber(item.avertissement_max)}</span></div>)}</div>}</div>}
        {step === 3 && <div className="wizard-section"><div className="wizard-heading"><ClipboardCheck size={20} /><div><h2>Valider le bassin</h2><p>Après création, AquaSilure génère une configuration brouillon, la valide puis l’active. Le bassin devient prêt à recevoir une installation IoT.</p></div></div><div className="wizard-summary"><div><span>Bassin</span><strong>{form.nom}</strong></div><div><span>Espèce</span><strong>{selectedSpecies?.nom_scientifique}</strong></div><div><span>Configuration</span><strong>Version 1 générée depuis le référentiel</strong></div><div><span>Prochaine étape</span><strong>Code d’installation pour le technicien</strong></div></div><label className="wizard-confirm"><input type="checkbox" checked={confirmed} onChange={(event) => setConfirmed(event.target.checked)} /> Je confirme que les informations du bassin et l’espèce sélectionnée sont correctes.</label></div>}
        <div className="wizard-actions"><Button variant="ghost" onClick={() => setStep((current) => Math.max(0, current - 1))} disabled={step === 0}><ChevronLeft size={16} /> Précédent</Button>{step < STEPS.length - 1 ? <Button onClick={() => setStep((current) => current + 1)} disabled={!canContinue()}>Continuer <ChevronRight size={16} /></Button> : <Button onClick={() => void createBasin()} loading={saving} disabled={!canContinue()}><CheckCircle2 size={16} /> Créer le bassin et préparer l’installation</Button>}</div>
      </Card>}
    </div>
  )
}
