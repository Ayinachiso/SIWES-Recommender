// This is where the student sees the companies they saved while
// browsing. Think of it like a personal shortlist. Anything they hit
// "Bookmark" on, from the Marketplace or the Recommendations page,
// ends up here so they can find it again when it's time to apply.
import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { apiFetch, BookmarkListResponse } from '../services/api'
import { ActionButton } from '../components/ActionButton'
import { Card } from '../components/Card'
import { Chip } from '../components/Chip'
import { EmptyState } from '../components/EmptyState'
import { Heading } from '../components/Heading'
import { SectionLabel } from '../components/SectionLabel'
import { Skeleton } from '../components/Skeleton'
import { theme } from '../theme'

const BookmarksPage: React.FC = () => {
  const [bookmarks, setBookmarks] = useState<BookmarkListResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [removing, setRemoving] = useState<number | null>(null)

  const load = async () => {
    const data = await apiFetch<BookmarkListResponse>('/students/bookmarks')
    setBookmarks(data)
    setLoading(false)
  }

  useEffect(() => {
    load()
  }, [])

  const handleRemove = async (companyId: number) => {
    setRemoving(companyId)
    try {
      await apiFetch(`/students/bookmarks/${companyId}`, { method: 'DELETE' })
      await load()
    } finally {
      setRemoving(null)
    }
  }

  return (
    <div style={{ display: 'grid', gap: theme.space[5] }}>
      <header
        style={{
          paddingBottom: theme.space[3],
          borderBottom: `1px solid ${theme.colors.border}`,
        }}
      >
        <SectionLabel>Saved for later</SectionLabel>
        <Heading level="display" style={{ marginTop: theme.space[2] }}>
          Your bookmarks
        </Heading>
        <p
          style={{
            marginTop: theme.space[2],
            maxWidth: 560,
            fontSize: 15,
            lineHeight: theme.lineHeight.relaxed,
            color: theme.colors.slate,
          }}
        >
          The companies you've tucked away while browsing. Use these as your
          shortlist when it's time to apply.
        </p>
      </header>

      {loading ? (
        <div style={{ display: 'grid', gap: theme.space[3] }}>
          <Skeleton height={100} radius={theme.radii.lg} />
          <Skeleton height={100} radius={theme.radii.lg} />
        </div>
      ) : !bookmarks || bookmarks.items.length === 0 ? (
        <Card>
          <EmptyState
            title="No bookmarks yet"
            description="Browse the marketplace or run recommendations, then click Bookmark on any company you want to revisit."
            action={
              <Link to="/marketplace" style={{ textDecoration: 'none' }}>
                <ActionButton label="Browse marketplace" />
              </Link>
            }
          />
        </Card>
      ) : (
        <div style={{ display: 'grid', gap: theme.space[3] }}>
          {bookmarks.items.map((b) => (
            <Card key={b.id} padding={4} elevation="subtle" interactive>
              <div
                style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'flex-start',
                  gap: theme.space[3],
                  flexWrap: 'wrap',
                }}
              >
                <div>
                  <SectionLabel>{b.industry_name}</SectionLabel>
                  <Heading level="h3" style={{ marginTop: 4 }}>{b.name}</Heading>
                  <p style={{ margin: '4px 0 0', fontSize: 14, color: theme.colors.muted }}>
                    {b.company_type}
                    {b.city_name ? ` · ${b.city_name}, ${b.city_state}` : ''}
                  </p>
                </div>
                <div style={{ display: 'flex', gap: 6, alignItems: 'center', flexWrap: 'wrap' }}>
                  {b.verified ? <Chip variant="warning" size="sm">Verified</Chip> : null}
                  <ActionButton
                    variant="ghost"
                    size="sm"
                    label={removing === b.id ? 'Removing…' : 'Remove'}
                    onClick={() => handleRemove(b.id)}
                    disabled={removing === b.id}
                  />
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  )
}

export default BookmarksPage
