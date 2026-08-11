import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { getErrorMessage } from '../api/client'
import { useAuth } from '../hooks/useAuth'
import { PasswordField } from '../components/PasswordField'
import { Button, Card } from '../components/ui'

export function LoginPage() {
  const { login, isAuthenticated, loading } = useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState('admin@aquasilure.cm')
  const [password, setPassword] = useState('Admin123!')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  if (!loading && isAuthenticated) return <Navigate to="/" replace />

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    setError('')
    setSubmitting(true)
    try {
      await login(email.trim(), password)
      navigate('/')
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="auth-page auth-simple-page">
      <div className="auth-simple-glow" aria-hidden="true" />
      <Card className="auth-card auth-simple-card">
        <div className="auth-simple-brand">
          <img src="/logo.png" alt="AquaSilure" />
          <div>
            <span className="eyebrow">Pilotage piscicole intelligent</span>
            <h1>AquaSilure</h1>
            <p>Accédez à vos exploitations, bassins et équipements connectés.</p>
          </div>
        </div>
        <form onSubmit={onSubmit} className="auth-simple-form">
          <label className="field">
            <span className="label">Adresse e-mail</span>
            <input
              className="input"
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              required
              autoComplete="username"
              placeholder="vous@exemple.com"
            />
          </label>
          <PasswordField
            label="Mot de passe"
            value={password}
            onChange={setPassword}
            autoComplete="current-password"
            helper="Utilisez l’icône œil pour afficher ou masquer votre saisie."
          />
          {error && <p className="error-text" role="alert">{error}</p>}
          <Button type="submit" loading={submitting} className="auth-submit">
            Se connecter
          </Button>
        </form>
        <p className="auth-simple-foot">
          Pas encore de compte ? <Link to="/register">Créer mon espace</Link>
        </p>
      </Card>
    </div>
  )
}
