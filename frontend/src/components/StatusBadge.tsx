import React from 'react'
import { theme } from '../theme'

// This is the small coloured pill we drop on a card to show its
// state, like "Verified", "Unverified", or "Paid". You pick a tone:
// neutral grey for a quiet label, green when the thing is good, or
// amber when it needs attention.
type StatusBadgeProps = {
  label: string
  tone?: 'neutral' | 'success' | 'warning'
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ label, tone = 'neutral' }) => {
  const tones: Record<string, React.CSSProperties> = {
    neutral: { background: '#e2e8f0', color: theme.colors.slate },
    success: { background: '#dcfce7', color: '#14532d' },
    warning: { background: '#fef3c7', color: '#92400e' },
  }

  return (
    <span
      style={{
        padding: '4px 10px',
        borderRadius: 999,
        fontSize: '12px',
        fontWeight: 600,
        letterSpacing: '0.04em',
        ...tones[tone],
      }}
    >
      {label}
    </span>
  )
}
