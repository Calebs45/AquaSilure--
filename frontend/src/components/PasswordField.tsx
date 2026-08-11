import { useId, useState } from 'react'
import { Eye, EyeOff } from 'lucide-react'

type PasswordFieldProps = {
  label: string
  value: string
  onChange: (value: string) => void
  autoComplete: 'current-password' | 'new-password'
  minLength?: number
  helper?: string
  required?: boolean
}

export function PasswordField({
  label,
  value,
  onChange,
  autoComplete,
  minLength,
  helper,
  required = true,
}: PasswordFieldProps) {
  const [visible, setVisible] = useState(false)
  const id = useId()

  return (
    <div className="field password-field">
      <label className="label" htmlFor={id}>{label}</label>
      <div className="password-control">
        <input
          id={id}
          className="input"
          type={visible ? 'text' : 'password'}
          minLength={minLength}
          value={value}
          onChange={(event) => onChange(event.target.value)}
          required={required}
          autoComplete={autoComplete}
        />
        <button
          className="password-visibility"
          type="button"
          onClick={() => setVisible((current) => !current)}
          aria-label={visible ? 'Masquer le mot de passe' : 'Afficher le mot de passe'}
          title={visible ? 'Masquer le mot de passe' : 'Afficher le mot de passe'}
        >
          {visible ? <EyeOff size={18} /> : <Eye size={18} />}
        </button>
      </div>
      {helper && <p className="field-helper">{helper}</p>}
    </div>
  )
}
