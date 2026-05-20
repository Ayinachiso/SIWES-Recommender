// This page keeps a record of every time the student has asked the
// system for recommendations. Each row is one of those runs. If you
// click "View details" on any row, we open it up and show you the
// top 10 companies that came out of that particular run.
import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  apiFetch,
  RecommendationHistoryResponse,
  RecommendationSessionDetails,
} from '../services/api'
import { ActionButton } from '../components/ActionButton'
import { Card } from '../components/Card'
import { Chip } from '../components/Chip'
import { EmptyState } from '../components/EmptyState'
import { Heading } from '../components/Heading'
import { SectionLabel } from '../components/SectionLabel'
import { Skeleton } from '../components/Skeleton'
import { theme } from '../theme'

const HistoryPage: React.FC = () => {
  const [history, setHistory] = useState<RecommendationHistoryResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [openSession, setOpenSession] = useState<RecommendationSessionDetails | null>(null)
  const [loadingSession, setLoadingSession] = useState<number | null>(null)

  useEffect(() => {
    const load = async () => {
      const data = await apiFetch<RecommendationHistoryResponse>(
        '/students/recommendations/history',
      )
      setHistory(data)
      setLoading(false)
    }
    load()
  }, [])

  const openDetails = async (sessionId: number) => {
    setLoadingSession(sessionId)
    try {
      const data = await apiFetch<RecommendationSessionDetails>(
        `/students/recommendations/history/${sessionId}`,
      )
      setOpenSession(data)
    } finally {
      setLoadingSession(null)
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
        <SectionLabel>Past runs</SectionLabel>
        <Heading level="display" style={{ marginTop: theme.space[2] }}>
          Recommendation history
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
          Every recommendation set you've generated, saved with its strategy and rank
          ordering so you can compare how your matches have evolved.
        </p>
      </header>

      {loading ? (
        <div style={{ display: 'grid', gap: theme.space[3] }}>
          <Skeleton height={64} />
          <Skeleton height={64} />
          <Skeleton height={64} />
        </div>
      ) : !history || history.sessions.length === 0 ? (
        <Card>
          <EmptyState
            title="No recommendation history yet"
            description="Once you generate your first recommendations, every session will be saved here so you can compare runs over time."
            action={
              <Link to="/recommendations" style={{ textDecoration: 'none' }}>
                <ActionButton label="Run your first recommendation" />
              </Link>
            }
          />
        </Card>
      ) : (
        <div style={{ display: 'grid', gap: theme.space[3] }}>
          {history.sessions.map((s) => (
            <Card key={s.session_id} padding={4} elevation="subtle" interactive>
              <div
                style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  gap: theme.space[3],
                  flexWrap: 'wrap',
                }}
              >
                <div>
                  <SectionLabel>Session #{s.session_id}</SectionLabel>
                  <Heading level="h3" style={{ marginTop: 4 }}>
                    {s.result_count} recommendations
                  </Heading>
                  <div style={{ marginTop: 6 }}>
                    <Chip variant="accent" size="sm">{s.recommendation_strategy}</Chip>
                  </div>
                </div>
                <ActionButton
                  variant="secondary"
                  size="sm"
                  label={loadingSession === s.session_id ? 'Loading…' : 'View details'}
                  onClick={() => openDetails(s.session_id)}
                />
              </div>

              {openSession && openSession.session_id === s.session_id ? (
                <div
                  style={{
                    marginTop: theme.space[4],
                    paddingTop: theme.space[4],
                    borderTop: `1px solid ${theme.colors.border}`,
                  }}
                >
                  {openSession.results.slice(0, 10).map((r) => (
                    <div
                      key={r.company_id}
                      style={{
                        display: 'grid',
                        gridTemplateColumns: '40px minmax(0, 1fr) 60px',
                        gap: theme.space[3],
                        alignItems: 'center',
                        padding: '8px 0',
                        borderBottom: `1px solid ${theme.colors.border}`,
                        fontSize: 14,
                      }}
                    >
                      <span style={{ color: theme.colors.muted, fontFamily: theme.fonts.mono, fontSize: 12 }}>
                        #{r.rank_position}
                      </span>
                      <span style={{ fontWeight: theme.fontWeight.semibold, color: theme.colors.ink }}>
                        {r.company_name}
                        <span style={{ marginLeft: 8, fontSize: 12, color: theme.colors.muted, fontWeight: theme.fontWeight.regular }}>
                          {r.industry_name}
                        </span>
                      </span>
                      <span
                        style={{
                          textAlign: 'right',
                          fontFamily: theme.fonts.heading,
                          fontWeight: theme.fontWeight.bold,
                          color: theme.colors.accent,
                        }}
                      >
                        {(r.final_score * 100).toFixed(0)}
                      </span>
                    </div>
                  ))}
                </div>
              ) : null}
            </Card>
          ))}
        </div>
      )}
    </div>
  )
}

export default HistoryPage
