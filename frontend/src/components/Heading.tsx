import React from 'react'
import { theme } from '../theme'

// This is our standard heading. Every page uses it instead of
// writing raw <h1>, <h2> tags so the sizing and the fonts stay
// consistent across the app. The bigger headings (display, h1, h2)
// use our serif font for a more polished editorial feel, the
// smaller ones use the clean sans-serif so things stay readable.

type HeadingLevel = 'display' | 'h1' | 'h2' | 'h3' | 'h4' | 'h5' | 'h6'

const PRESETS: Record<
  HeadingLevel,
  { tag: keyof JSX.IntrinsicElements; size: number; weight: number; family: string; letter: string }
> = {
  display: { tag: 'h1', size: theme.fontSize['3xl'], weight: theme.fontWeight.bold,    family: theme.fonts.heading, letter: theme.letterSpacing.tight },
  h1:      { tag: 'h1', size: theme.fontSize['2xl'], weight: theme.fontWeight.bold,    family: theme.fonts.heading, letter: theme.letterSpacing.tight },
  h2:      { tag: 'h2', size: theme.fontSize.xl,    weight: theme.fontWeight.semibold, family: theme.fonts.heading, letter: theme.letterSpacing.tight },
  h3:      { tag: 'h3', size: theme.fontSize.lg,    weight: theme.fontWeight.semibold, family: theme.fonts.body,    letter: theme.letterSpacing.normal },
  h4:      { tag: 'h4', size: theme.fontSize.base,  weight: theme.fontWeight.semibold, family: theme.fonts.body,    letter: theme.letterSpacing.normal },
  h5:      { tag: 'h5', size: theme.fontSize.sm,    weight: theme.fontWeight.semibold, family: theme.fonts.body,    letter: theme.letterSpacing.normal },
  h6:      { tag: 'h6', size: theme.fontSize.xs,    weight: theme.fontWeight.semibold, family: theme.fonts.body,    letter: theme.letterSpacing.label },
}

type HeadingProps = {
  level?: HeadingLevel
  children: React.ReactNode
  color?: string
  style?: React.CSSProperties
}

export const Heading: React.FC<HeadingProps> = ({
  level = 'h2',
  children,
  color = theme.colors.ink,
  style,
}) => {
  const preset = PRESETS[level]
  const Tag = preset.tag as keyof JSX.IntrinsicElements
  return (
    <Tag
      style={{
        margin: 0,
        fontFamily: preset.family,
        fontSize: preset.size,
        fontWeight: preset.weight,
        lineHeight: theme.lineHeight.tight,
        letterSpacing: preset.letter,
        color,
        ...style,
      }}
    >
      {children}
    </Tag>
  )
}
