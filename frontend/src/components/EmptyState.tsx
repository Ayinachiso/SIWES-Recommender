import React from 'react'
import { theme } from '../theme'
import { Heading } from './Heading'

// This is what we show when a list is empty. For example, when the
// student hasn't bookmarked anything yet, or no companies matched
// their filter. We don't want a sad blank space, but we also don't
// want a goofy illustration. So we just show a small headline, a
// short sentence explaining what's going on, and a button telling
// them what to do next.

type EmptyStateProps = {
  title: string
  description?: string
  action?: React.ReactNode
}

export const EmptyState: React.FC<EmptyStateProps> = ({ title, description, action }) => (
  <div
    style={{
      borderTop: `1px solid ${theme.colors.border}`,
      padding: `${theme.space[6]}px ${theme.space[4]}px`,
      textAlign: 'center',
      color: theme.colors.muted,
    }}
  >
    <Heading level="h3" color={theme.colors.ink}>
      {title}
    </Heading>
    {description ? (
      <p style={{ margin: `${theme.space[2]}px auto 0`, maxWidth: 420, color: theme.colors.slate }}>
        {description}
      </p>
    ) : null}
    {action ? <div style={{ marginTop: theme.space[4] }}>{action}</div> : null}
  </div>
)
