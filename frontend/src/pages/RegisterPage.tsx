import { useState } from 'react'
import type { FormEvent } from 'react'
import { ArrowRight, Check, CircleUserRound, Waves } from 'lucide-react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { getErrorMessage } from '../api/client'
import { useAuth } from '../hooks/useAuth'
import { PasswordField } from '../components/PasswordField'
import { Button } from '../components/ui'

export function RegisterPage() {
  const { register, isAuthenticated, loading } = useAuth()
  const navigate = useNavigate()
  const [form, setForm] = useState({ prenom: '', nom: '', email: '', mot_de_passe: '' })
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  if (!loading && isAuthenticated) return <Navigate to="/" replace />

  async function onSubmit(event: FormEvent) {
    event.preventDefault(); setError(''); setSubmitting(true)
    try { await register(form); navigate('/') } catch (err) { setError(getErrorMessage(err)) } finally { setSubmitting(false) }
  }

  return (
    <div className="auth-page auth-page-shell auth-register-shell">
      <div className="auth-watermark" aria-hidden="true" />
      <section className="auth-showcase">
        <div className="auth-logo-stage small"><div className="auth-logo-ring ring-one" /><img src="/logo.png" alt="Logo AquaSilure" /></div>
        <div className="auth-brand-copy"><span className="eyebrow">Créer votre espace</span><h1>Commencez avec une<br /><em>vision plus claire.</em></h1><p>Votre compte crée un espace sécurisé pour organiser vos exploitations, bassins et équipements connectés.</p></div>
        <div className="auth-steps"><span><i><Check size={13} /></i> Créez votre profil</span><span><i><Check size={13} /></i> Ajoutez une exploitation</span><span><i><Check size={13} /></i> Connectez vos stations</span></div>
      </section>
      <main className="auth-panel">
        <div className="auth-panel-top"><span className="eyebrow">Compte propriétaire</span><h2>Créer mon espace</h2><p>Renseignez vos informations. Vous pourrez ensuite créer votre première exploitation.</p></div>
        <form onSubmit={onSubmit} className="auth-form">
          <div className="auth-two-columns"><label className="field"><span className="label">Prénom</span><input className="input" value={form.prenom} onChange={(event) => setForm({ ...form, prenom: event.target.value })} required autoComplete="given-name" placeholder="Votre prénom" /></label><label className="field"><span className="label">Nom</span><input className="input" value={form.nom} onChange={(event) => setForm({ ...form, nom: event.target.value })} required autoComplete="family-name" placeholder="Votre nom" /></label></div>
          <label className="field"><span className="label">Adresse e-mail</span><input className="input" type="email" value={form.email} onChange={(event) => setForm({ ...form, email: event.target.value })} required autoComplete="email" placeholder="vous@exemple.com" /></label>
          <PasswordField label="Créer un mot de passe" value={form.mot_de_passe} onChange={(value) => setForm({ ...form, mot_de_passe: value })} autoComplete="new-password" minLength={8} helper="8 caractères minimum. Vous pouvez afficher le mot de passe avant de créer le compte." />
          {error && <div className="auth-error" role="alert">{error}</div>}
          <Button type="submit" loading={submitting} className="auth-submit"><CircleUserRound size={17} /> Créer et ouvrir mon espace <ArrowRight size={17} /></Button>
        </form>
        <div className="auth-panel-foot"><Waves size={14} /><span>Déjà inscrit ?</span><Link to="/login">Se connecter</Link></div>
      </main>
    </div>
  )
}
