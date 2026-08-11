import { useCallback, useEffect, useMemo, useState } from 'react'
import { ShieldCheck, UserMinus, UserPlus, UsersRound } from 'lucide-react'
import { exploitationApi, memberApi } from '../api/services'
import { getErrorMessage } from '../api/client'
import type { ExploitationWithRole, Membre, RoleMembre } from '../types/api'
import { Badge, Button, Card, EmptyState, LoadingBlock, PageHeader } from '../components/ui'
import { formatDateTime } from '../lib/format'

const roles: RoleMembre[] = ['PROPRIETAIRE', 'GESTIONNAIRE', 'TECHNICIEN', 'OBSERVATEUR']

function memberVariant(role: RoleMembre) {
  if (role === 'PROPRIETAIRE') return 'violet' as const
  if (role === 'GESTIONNAIRE') return 'info' as const
  if (role === 'TECHNICIEN') return 'warning' as const
  return 'muted' as const
}

export function MembersPage() {
  const [exploitations, setExploitations] = useState<ExploitationWithRole[]>([])
  const [idExploitation, setIdExploitation] = useState<number | null>(null)
  const [members, setMembers] = useState<Membre[]>([])
  const [email, setEmail] = useState('')
  const [role, setRole] = useState<RoleMembre>('OBSERVATEUR')
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  const selected = useMemo(
    () => exploitations.find((item) => item.id_exploitation === idExploitation),
    [exploitations, idExploitation],
  )
  const canManage = selected?.role === 'PROPRIETAIRE'

  const load = useCallback(async (target?: number | null) => {
    setLoading(true)
    try {
      const exps = await exploitationApi.listMine()
      setExploitations(exps)
      const activeId = target ?? idExploitation ?? exps[0]?.id_exploitation ?? null
      setIdExploitation(activeId)
      setMembers(activeId ? await memberApi.list(activeId) : [])
      setError('')
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }, [idExploitation])

  useEffect(() => {
    void load()
  }, [load])

  async function invite(event: React.FormEvent) {
    event.preventDefault()
    if (!idExploitation || !email.trim()) return
    setSaving(true)
    setMessage('')
    try {
      await memberApi.invite(idExploitation, { email: email.trim(), role })
      setEmail('')
      setRole('OBSERVATEUR')
      setMessage('Membre ajouté à l’exploitation.')
      await load(idExploitation)
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  async function action(member: Membre, kind: 'activate' | 'deactivate' | 'remove' | 'role', nextRole?: RoleMembre) {
    if (!idExploitation) return
    setSaving(true)
    setMessage('')
    try {
      if (kind === 'activate') await memberApi.activate(idExploitation, member.id_utilisateur)
      if (kind === 'deactivate') await memberApi.deactivate(idExploitation, member.id_utilisateur)
      if (kind === 'remove') await memberApi.remove(idExploitation, member.id_utilisateur)
      if (kind === 'role' && nextRole) await memberApi.changeRole(idExploitation, member.id_utilisateur, nextRole)
      setMessage(kind === 'remove' ? 'Membre retiré de l’exploitation.' : 'Droits mis à jour.')
      await load(idExploitation)
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="page">
      <PageHeader
        title="Membres et accès"
        subtitle="Gérez les adhésions par exploitation. Les comptes globaux ne sont jamais modifiés ici."
        actions={<Button variant="ghost" onClick={() => void load(idExploitation)}>Actualiser</Button>}
      />

      {error && <p className="error-text">{error}</p>}
      {message && <p className="success-text">{message}</p>}

      <Card title="Périmètre d’administration">
        <div className="member-scope-grid">
          <label className="field">
            <span className="label">Exploitation</span>
            <select
              className="input"
              value={idExploitation ?? ''}
              onChange={(event) => void load(Number(event.target.value))}
            >
              {exploitations.map((exp) => <option key={exp.id_exploitation} value={exp.id_exploitation}>{exp.nom}</option>)}
            </select>
          </label>
          <div className="toolbar-note">
            <ShieldCheck size={18} />
            <span>{canManage ? 'Vous êtes propriétaire : gestion des accès autorisée.' : 'Lecture seule : seul le propriétaire peut gérer les accès.'}</span>
          </div>
        </div>
      </Card>

      {canManage && (
        <Card title="Ajouter ou réactiver un membre">
          <form className="form-grid form-grid-3" onSubmit={invite}>
            <label className="field">
              <span className="label">Adresse e-mail du compte existant</span>
              <input className="input" type="email" value={email} onChange={(event) => setEmail(event.target.value)} placeholder="nom@exemple.com" required />
            </label>
            <label className="field">
              <span className="label">Rôle dans cette exploitation</span>
              <select className="input" value={role} onChange={(event) => setRole(event.target.value as RoleMembre)}>
                {roles.map((item) => <option key={item} value={item}>{item}</option>)}
              </select>
            </label>
            <div className="form-action"><Button type="submit" loading={saving}><UserPlus size={16} /> Ajouter le membre</Button></div>
          </form>
        </Card>
      )}

      <Card title={<span className="title-with-icon"><UsersRound size={16} /> Membres de l’exploitation</span>}>
        {loading ? <LoadingBlock rows={6} /> : members.length === 0 ? (
          <EmptyState title="Aucun membre" hint="Ajoutez un utilisateur déjà inscrit sur AquaSilure." />
        ) : (
          <div className="member-list">
            {members.map((member) => (
              <article key={member.id_utilisateur} className="member-row">
                <div className="member-avatar">{`${member.prenom?.[0] || 'U'}${member.nom?.[0] || ''}`.toUpperCase()}</div>
                <div className="member-identity">
                  <strong>{member.prenom || 'Utilisateur'} {member.nom || ''}</strong>
                  <span>{member.email || 'E-mail non disponible'} · ajouté le {formatDateTime(member.date_adhesion)}</span>
                </div>
                <Badge variant={member.est_actif ? 'success' : 'muted'}>{member.est_actif ? 'Adhésion active' : 'Adhésion inactive'}</Badge>
                <Badge variant={member.compte_est_actif === false ? 'danger' : 'info'}>{member.compte_est_actif === false ? 'Compte désactivé' : 'Compte actif'}</Badge>
                {canManage ? (
                  <div className="member-actions">
                    <select className="compact-select" value={member.role} onChange={(event) => void action(member, 'role', event.target.value as RoleMembre)} disabled={saving} aria-label={`Rôle de ${member.email}`}>
                      {roles.map((item) => <option key={item} value={item}>{item}</option>)}
                    </select>
                    <Button className="btn-sm" variant="ghost" onClick={() => void action(member, member.est_actif ? 'deactivate' : 'activate')} disabled={saving}>
                      {member.est_actif ? 'Désactiver' : 'Réactiver'}
                    </Button>
                    <Button className="btn-sm" variant="danger" onClick={() => void action(member, 'remove')} disabled={saving} title="Retirer de cette exploitation">
                      <UserMinus size={14} />
                    </Button>
                  </div>
                ) : <Badge variant={memberVariant(member.role)}>{member.role}</Badge>}
              </article>
            ))}
          </div>
        )}
      </Card>
    </div>
  )
}
