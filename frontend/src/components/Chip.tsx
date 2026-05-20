import React from 'react'
import { theme } from '../theme'

// A Chip is the small rounded pill you see all over the app. We use
// it for the tags a student has picked (skills, tools, cities),
// status labels like "Verified" or "Paid", and little filter
// buttons. If you pass an `onRemove` function we add a tiny × so
// the user can click to remove it.

type ChipVariant = 'neutral' | 'accent' | 'success' | 'warning' | 'danger'

type ChipProps = {
  children: React.ReactNode
  variant?: ChipVariant
  onRemove?: () => void
  size?: 'sm' | 'md'
}

const STYLE_BY_VARIANT: Record<ChipVariant, { bg: string; fg: string; border: string }> = {
  neutral: {
    bg: theme.colors.surfaceSunken,
    fg: theme.colors.slate,
    border: theme.colors.border,
  },
  accent: {
    bg: theme.colors.accentSoft,
    fg: theme.colors.accentDark,
    border: '#e7d2bf',
  },
  success: {
    bg: theme.colors.successSoft,
    fg: theme.colors.success,
    border: '#bcd9c8',
  },
  warning: {
    bg: theme.colors.warningSoft,
    fg: theme.colors.warning,
    border: '#e8cf99',
  },
  danger: {
    bg: theme.colors.dangerSoft,
    fg: theme.colors.danger,
    border: '#e5b8b0',
  },
}

export const Chip: React.FC<ChipProps> = ({
  children,
  variant = 'neutral',
  onRemove,
  size = 'md',
}) => {
  const palette = STYLE_BY_VARIANT[variant]
  const padY = size === 'sm' ? 3 : 5
  const padX = size === 'sm' ? 8 : 10
  return (
    <span
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: 6,
        background: palette.bg,
        color: palette.fg,
        border: `1px solid ${palette.border}`,
        borderRadius: theme.radii.full,
        padding: `${padY}px ${padX}px`,
        fontSize: size === 'sm' ? 11 : 12,
        fontWeight: theme.fontWeight.semibold,
        lineHeight: 1,
        whiteSpace: 'nowrap',
      }}
    >
      <span>{children}</span>
      {onRemove ? (
        <button
          type="button"
          onClick={(e) => {
            e.stopPropagation()
            onRemove()
          }}
          aria-label="Remove"
          style={{
            background: 'transparent',
            border: 'none',
            color: palette.fg,
            cursor: 'pointer',
            padding: 0,
            margin: 0,
            fontSize: 14,
            lineHeight: 1,
            opacity: 0.7,
            transition: `opacity ${theme.motion.fast}`,
          }}
          onMouseEnter={(e) => ((e.currentTarget.style.opacity = '1'))}
          onMouseLeave={(e) => ((e.currentTarget.style.opacity = '0.7'))}
        >
          ×
        </button>
      ) : null}
    </span>
  )
}
