import React from 'react'
import { theme } from '../theme'

// The Card is the white box you see all over the app holding chunks
// of content together. You can ask for a softer or stronger shadow
// (that's the "elevation"), a special orange border (the "accent"
// look, used for things we want to highlight), and you can make the
// card lift up a little when the mouse hovers over it.

type Elevation = 'flat' | 'subtle' | 'raised' | 'floating'

type CardProps = {
  children: React.ReactNode
  elevation?: Elevation
  accent?: boolean
  interactive?: boolean
  padding?: keyof typeof theme.space
  style?: React.CSSProperties
  onClick?: () => void
}

const SHADOW_BY_ELEVATION: Record<Elevation, string> = {
  flat:     theme.shadow.none,
  subtle:   theme.shadow.subtle,
  raised:   theme.shadow.raised,
  floating: theme.shadow.floating,
}

export const Card: React.FC<CardProps> = ({
  children,
  elevation = 'subtle',
  accent = false,
  interactive = false,
  padding = 5,
  style,
  onClick,
}) => {
  const [hover, setHover] = React.useState(false)
  return (
    <div
      onClick={onClick}
      onMouseEnter={() => interactive && setHover(true)}
      onMouseLeave={() => interactive && setHover(false)}
      style={{
        background: theme.colors.surface,
        border: `1px solid ${accent ? theme.colors.accent : theme.colors.border}`,
        borderRadius: theme.radii.lg,
        padding: theme.space[padding],
        boxShadow: hover && interactive ? theme.shadow.floating : SHADOW_BY_ELEVATION[elevation],
        transition: `box-shadow ${theme.motion.base}, transform ${theme.motion.base}, border-color ${theme.motion.base}`,
        // IMPORTANT, only apply a non-none transform when actually hovering.
        // Setting transform: translateY(0) at rest creates a stacking context
        // and traps any descendant z-index (e.g. open Combobox dropdowns)
        // inside this card, so later cards paint over the popover.
        transform: hover && interactive ? 'translateY(-2px)' : 'none',
        cursor: interactive ? 'pointer' : 'default',
        ...style,
      }}
    >
      {children}
    </div>
  )
}
