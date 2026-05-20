import React from 'react'
import { theme } from '../theme'

// This is our standard button. We have a few looks for it:
//   primary  is the solid orange one, used for the main action
//            on a page (like "Save" or "Generate").
//   secondary has a soft background, used when there are a few
//            buttons sitting near each other.
//   ghost    is see-through with just an outline, for less
//            important actions.
//   danger   is red, only when the button deletes something.
//   link     looks like a plain text link.
// All of them animate a little when the user hovers, clicks, or
// focuses with the keyboard, so the page feels responsive.

type Variant = 'primary' | 'secondary' | 'ghost' | 'danger' | 'link'
type Size = 'sm' | 'md' | 'lg'

type ActionButtonProps = {
  label: string
  onClick?: (e: React.MouseEvent<HTMLButtonElement>) => void
  type?: 'button' | 'submit' | 'reset'
  variant?: Variant
  size?: Size
  disabled?: boolean
  loading?: boolean
  iconLeft?: React.ReactNode
  iconRight?: React.ReactNode
  fullWidth?: boolean
}

const SIZE_MAP: Record<Size, { padY: number; padX: number; font: number; gap: number }> = {
  sm: { padY: 6,  padX: 12, font: 13, gap: 6 },
  md: { padY: 9,  padX: 18, font: 14, gap: 8 },
  lg: { padY: 12, padX: 24, font: 15, gap: 10 },
}

export const ActionButton: React.FC<ActionButtonProps> = ({
  label,
  onClick,
  type = 'button',
  variant = 'primary',
  size = 'md',
  disabled = false,
  loading = false,
  iconLeft,
  iconRight,
  fullWidth = false,
}) => {
  const [hover, setHover] = React.useState(false)
  const [active, setActive] = React.useState(false)
  const sizing = SIZE_MAP[size]

  const palette = (() => {
    switch (variant) {
      case 'primary':
        return {
          bg: hover ? theme.colors.accentDark : theme.colors.accent,
          color: '#fff',
          border: 'transparent',
          shadow: hover ? theme.shadow.raised : theme.shadow.subtle,
        }
      case 'secondary':
        return {
          bg: hover ? theme.colors.surfaceSunken : theme.colors.surface,
          color: theme.colors.ink,
          border: theme.colors.border,
          shadow: theme.shadow.subtle,
        }
      case 'ghost':
        return {
          bg: hover ? theme.colors.surfaceSunken : 'transparent',
          color: theme.colors.slate,
          border: theme.colors.border,
          shadow: 'none',
        }
      case 'danger':
        return {
          bg: hover ? '#7e1f1f' : theme.colors.danger,
          color: '#fff',
          border: 'transparent',
          shadow: hover ? theme.shadow.raised : theme.shadow.subtle,
        }
      case 'link':
        return {
          bg: 'transparent',
          color: hover ? theme.colors.accentDark : theme.colors.accent,
          border: 'transparent',
          shadow: 'none',
        }
    }
  })()

  const isLink = variant === 'link'

  return (
    <button
      type={type}
      onClick={onClick}
      disabled={disabled || loading}
      onMouseEnter={() => setHover(true)}
      onMouseLeave={() => { setHover(false); setActive(false) }}
      onMouseDown={() => setActive(true)}
      onMouseUp={() => setActive(false)}
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        justifyContent: 'center',
        gap: sizing.gap,
        background: palette.bg,
        color: palette.color,
        border: `1px solid ${palette.border}`,
        borderRadius: isLink ? 0 : theme.radii.full,
        padding: isLink ? 0 : `${sizing.padY}px ${sizing.padX}px`,
        fontSize: sizing.font,
        fontWeight: theme.fontWeight.semibold,
        letterSpacing: '0.01em',
        cursor: disabled || loading ? 'not-allowed' : 'pointer',
        opacity: disabled ? 0.5 : 1,
        boxShadow: palette.shadow,
        transform: active ? 'translateY(1px)' : 'translateY(0)',
        transition: `background ${theme.motion.fast}, box-shadow ${theme.motion.fast}, transform ${theme.motion.fast}, color ${theme.motion.fast}`,
        width: fullWidth ? '100%' : 'auto',
        textDecoration: isLink ? 'underline' : 'none',
        textUnderlineOffset: isLink ? 3 : undefined,
        textDecorationThickness: isLink ? 1 : undefined,
      }}
    >
      {iconLeft}
      <span>{loading ? 'Working…' : label}</span>
      {iconRight}
    </button>
  )
}
