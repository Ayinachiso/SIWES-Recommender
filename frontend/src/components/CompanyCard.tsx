import React from 'react'
import { MarketplaceCompany } from '../services/api'
import { theme } from '../theme'
import { ActionButton } from './ActionButton'
import { StatusBadge } from './StatusBadge'

// This is the card we show for each company in the marketplace.
// It carries the company name, the industry, the city, a short
// description, a small Verified pill if the company is verified,
// a link to their website, and a Bookmark button so the student
// can save it for later.
export const CompanyCard: React.FC<{
  company: MarketplaceCompany
  onBookmark?: () => void
}> = ({ company, onBookmark }) => {
  return (
    <article
      style={{
        borderRadius: theme.radii.lg,
        border: `1px solid ${theme.colors.border}`,
        padding: '18px',
        background: '#fff',
        display: 'flex',
        flexDirection: 'column',
        gap: '12px',
        boxShadow: theme.shadow.soft,
      }}
    >
      <div style={{ display: 'flex', justifyContent: 'space-between', gap: '12px' }}>
        <div>
          <h3
            style={{
              margin: 0,
              fontSize: '18px',
              color: theme.colors.ink,
              fontFamily: theme.fonts.heading,
            }}
          >
            {company.name}
          </h3>
          <p style={{ margin: '6px 0 0', color: theme.colors.muted }}>
            {company.industry_name} · {company.company_type}
          </p>
        </div>
        <StatusBadge label={company.verified ? 'Verified' : 'Unverified'} tone={company.verified ? 'success' : 'neutral'} />
      </div>
      <p style={{ margin: 0, color: theme.colors.slate }}>
        {company.description || 'No description provided yet.'}
      </p>
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '10px', color: theme.colors.muted }}>
        <span>{company.city_name || 'Location TBD'} {company.city_state ? `(${company.city_state})` : ''}</span>
        {company.website_url ? (
          <a href={company.website_url} target="_blank" rel="noreferrer" style={{ color: theme.colors.accent }}>
            Website
          </a>
        ) : null}
      </div>
      {onBookmark ? <ActionButton label="Bookmark" onClick={onBookmark} /> : null}
    </article>
  )
}
