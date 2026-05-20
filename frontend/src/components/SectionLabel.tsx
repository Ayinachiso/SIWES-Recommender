import React from 'react'
import { theme } from '../theme'

// This is the tiny uppercase label you see sitting above most of
// our headings, like "TOP MATCHES" or "PROFILE COMPLETENESS". It's
// a small thing but it makes the page feel more like a magazine
// layout and less like a default admin dashboard.

type SectionLabelProps = {
  children: React.ReactNode
  color?: string
  style?: React.CSSProperties
}

export const SectionLabel: React.FC<SectionLabelProps> = ({
  children,
  color = theme.colors.muted,
  style,
}) => (
  <span
    style={{
      fontSize: 11,
      fontWeight: theme.fontWeight.semibold,
      letterSpacing: theme.letterSpacing.label,
      textTransform: 'uppercase',
      color,
      ...style,
    }}
  >
    {children}
  </span>
)
