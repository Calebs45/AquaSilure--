import { useState } from 'react'
import { KeyRound, PencilLine, Save, ShieldCheck } from 'lucide-react'
import { authApi } from '../api/services'
import { getErrorMessage } from '../api/client'
import { useAuth } from '../hooks/useAuth'
import { PasswordField } from '../components/PasswordField'
import { Badge, Button, Card, PageHeader } from '../components/ui'

export function ProfilePage() {
  const { user, isTechnicien, refreshUser } = useAuth()
  const [edit, setEdit] = useState(false)
  const [profile, setProfile] = useState({ prenom: user?.prenom || '', nom: user?.nom || '' })
  const [password, setPassword] = useState({ current: '', next: '' })
  const [saving, setSaving] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  async function saveProfile(event: React.FormEvent) {
    event.preventDefault(); setSaving(true); setError(''); setMessage('')
    try {
      await authApi.updateMe(profile); await refreshUser(); setEdit(false); setMessage('Profil mis à jour.')
    } catch (err) { setError(getErrorMessage(err)) } finally { setSaving(false) }
  }

  async function changePassword(event: React.FormEvent) {
    event.preventDefault(); setSaving(true); setError(''); setMessage('')
    try {
      await authApi.changePassword({ mot_de_passe_actuel: password.current, nouveau_mot_de_passe: password.next })
      setPassword({ current: '', next: '' }); setMessage('Mot de passe mis à jour.')
    } catch (err) { setError(getErrorMessage(err)) } finally { setSaving(false) }
  }

  return (
    <div className="page">
      <PageHeader title="Profil et sécurité" subtitle="Gérez vos informations personnelles et vos identifiants." />
      {error && <p className="error-text">{error}</p>}{message && <p className="success-text">{message}</p>}
      <div className="grid grid-12"><Card className="span-7" title="Informations du compte" action={<Button variant="ghost" className="btn-sm" onClick={() => setEdit((value) => !value)}><PencilLine size={14} /> {edit ? 'Annuler' : 'Modifier'}</Button>}>{edit ? <form className="form-grid form-grid-2" onSubmit={saveProfile}><label className="field"><span className="label">Prénom</span><input className="input" value={profile.prenom} onChange={(event) => setProfile({ ...profile, prenom: event.target.value })} required /></label><label className="field"><span className="label">Nom</span><input className="input" value={profile.nom} onChange={(event) => setProfile({ ...profile, nom: event.target.value })} required /></label><div className="form-action"><Button type="submit" loading={saving}><Save size={16} /> Enregistrer</Button></div></form> : <div className="profile-grid"><div><span>Nom complet</span><strong>{user?.prenom} {user?.nom}</strong></div><div><span>Adresse e-mail</span><strong className="mono">{user?.email}</strong></div><div><span>Rôle plateforme</span><Badge variant={isTechnicien ? 'warning' : 'info'}>{isTechnicien ? 'Technicien AquaSilure' : 'Client AquaSilure'}</Badge></div><div><span>État du compte</span><Badge variant={user?.est_actif ? 'success' : 'danger'}>{user?.est_actif ? 'Compte actif' : 'Compte désactivé'}</Badge></div></div>}</Card><Card className="span-5" title={<span className="title-with-icon"><ShieldCheck size={16} /> Accès</span>}><p className="muted">Vos accès métier dépendent de votre rôle dans chaque exploitation. Les comptes et les adhésions sont gérés séparément.</p><div className="soft-divider" /><div className="profile-role"><Badge variant={isTechnicien ? 'warning' : 'info'}>{isTechnicien ? 'Surface technicien disponible' : 'Surface métier active'}</Badge><span>{isTechnicien ? 'Vous pouvez gérer le parc IoT et les opérations de maintenance.' : 'Vous pouvez superviser les exploitations auxquelles vous appartenez.'}</span></div></Card></div>
      <Card title={<span className="title-with-icon"><KeyRound size={16} /> Mot de passe</span>}><form className="form-grid password-change-form" onSubmit={changePassword}><PasswordField label="Mot de passe actuel" value={password.current} onChange={(value) => setPassword({ ...password, current: value })} autoComplete="current-password" /><PasswordField label="Nouveau mot de passe" value={password.next} onChange={(value) => setPassword({ ...password, next: value })} autoComplete="new-password" minLength={8} helper="8 caractères minimum." /><div className="form-action"><Button type="submit" loading={saving}>Mettre à jour</Button></div></form></Card>
    </div>
  )
}
