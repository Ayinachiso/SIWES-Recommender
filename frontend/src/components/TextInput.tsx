import React from 'react'
import { theme } from '../theme'

// This is our standard text box. You give it a label, a value, and
// a function that runs when the user types. It draws a soft border
// when nothing is happening, and a coloured ring around itself the
// moment the user clicks into it so they know it's the active field.
// You can also pass a "hint" string and it'll show up under the box
// in small grey text.

type TextInputProps = {
  label?: string
  value: string
  onChange: (next: string) => void
  placeholder?: string
  type?: string
  hint?: string
  disabled?: boolean
  id?: string
  // Native form attributes, important for browser password managers and
  // autofill. Pass `autoComplete="email"` on the email field of a login form,
  // `current-password` on the password field, `new-password` on register.
  // Without these hints Chrome/Edge/Firefox never offer to save the password.
  autoComplete?: string
  name?: string
  required?: boolean
}

export const TextInput: React.FC<TextInputProps> = ({
  label,
  value,
  onChange,
  placeholder,
  type = 'text',
  hint,
  disabled,
  id,
  autoComplete,
  name,
  required,
}) => {
  const [focus, setFocus] = React.useState(false)
  const inputId = id ?? React.useId()
  return (
    <label
      htmlFor={inputId}
      style={{
        display: 'flex',
        flexDirection: 'column',
        gap: 6,
        fontSize: 13,
        color: theme.colors.slate,
        fontWeight: theme.fontWeight.medium,
      }}
    >
      {label ? <span>{label}</span> : null}
      <input
        id={inputId}
        type={type}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        disabled={disabled}
        autoComplete={autoComplete}
        name={name}
        required={required}
        onFocus={() => setFocus(true)}
        onBlur={() => setFocus(false)}
        style={{
          width: '100%',
          padding: '10px 14px',
          fontSize: 14,
          color: theme.colors.ink,
          background: disabled ? theme.colors.surfaceSunken : theme.colors.surface,
          border: `1px solid ${focus ? theme.colors.accent : theme.colors.border}`,
          borderRadius: theme.radii.md,
          outline: 'none',
          boxShadow: focus ? `0 0 0 4px ${theme.colors.accentSoft}` : 'none',
          transition: `border-color ${theme.motion.fast}, box-shadow ${theme.motion.fast}`,
          fontFamily: theme.fonts.body,
        }}
      />
      {hint ? (
        <span style={{ fontSize: 12, color: theme.colors.muted, fontWeight: theme.fontWeight.regular }}>
          {hint}
        </span>
      ) : null}
    </label>
  )
}
