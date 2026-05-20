import React from 'react'
import { theme } from '../theme'

// This is the gentle grey shape we show while a page is still
// loading its data. It pulses softly so the user knows something
// is happening. Way nicer than a spinning wheel or the word
// "Loading…" sitting alone on the page.

type SkeletonProps = {
  height?: number | string
  width?: number | string
  radius?: number
  style?: React.CSSProperties
}

export const Skeleton: React.FC<SkeletonProps> = ({
  height = 16,
  width = '100%',
  radius = 6,
  style,
}) => (
  <div
    aria-hidden
    style={{
      height,
      width,
      borderRadius: radius,
      background: `linear-gradient(90deg, ${theme.colors.surfaceSunken} 0%, ${theme.colors.canvasMuted} 50%, ${theme.colors.surfaceSunken} 100%)`,
      backgroundSize: '200% 100%',
      animation: 'siwes-skeleton 1.4s ease-in-out infinite',
      ...style,
    }}
  />
)

// Inject the keyframes once. The selector check keeps this idempotent
// even though React might call the module multiple times on HMR.
if (typeof document !== 'undefined' && !document.getElementById('siwes-skeleton-anim')) {
  const tag = document.createElement('style')
  tag.id = 'siwes-skeleton-anim'
  tag.textContent = `
    @keyframes siwes-skeleton {
      0%   { background-position: 200% 0; }
      100% { background-position: -200% 0; }
    }
  `
  document.head.appendChild(tag)
}
