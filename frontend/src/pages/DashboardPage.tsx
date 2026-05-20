// This is the home page that the user lands on after signing in.
// It shows them how filled out their profile is, a quick peek at
// their last set of recommendations, a few numbers like how many
// bookmarks they have, and (only if they're an admin) a small tile
// showing how the model is doing right now.
import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  apiFetch,
  DashboardSummaryResponse,
  LatestRecommendationCompany,
} from '../services/api'
import { Card } from '../components/Card'
import { Heading } from '../components/Heading'
import { SectionLabel } from '../components/SectionLabel'
import { Skeleton } from '../components/Skeleton'
import { Chip } from '../components/Chip'
import { ActionButton } from '../components/ActionButton'
import { theme } from '../theme'

/*
 * DashboardPage, editorial layout.
 *
 *   1. Hero row: name + status + the headline completeness percentage.
 *   2. Stat strip: three to four numerical tiles in a cluster.
 *   3. Profile completeness card with progress bar and missing-checklist.
 *   4. Latest recommendation card with top 3 mini-cards.
 *   5. Admin-only model snapshot card.
 *
 * Everything composes against the design system, no hex values, no
 * one-off type sizes.
 */

const ProgressBar: React.FC<{ percent: number }> = ({ percent }) => {
  const clamped = Math.max(0, Math.min(100, percent))
  const color =
    clamped >= 80 ? theme.colors.success
    : clamped >= 50 ? theme.colors.accent
    : theme.colors.warning
  return (
    <div
      style={{
        height: 10,
        background: theme.colors.surfaceSunken,
        borderRadius: theme.radii.full,
        overflow: 'hidden',
        marginTop: theme.space[2],
      }}
    >
      <div
        style={{
          width: `${clamped}%`,
          height: '100%',
          background: color,
          borderRadius: theme.radii.full,
          transition: `width ${theme.motion.slow}`,
        }}
      />
    </div>
  )
}

const StatTile: React.FC<{ label: string; value: React.ReactNode; sub?: string }> = ({
  label,
  value,
  sub,
}) => (
  <Card padding={4} elevation="subtle" style={{ flex: '1 1 160px', minWidth: 160 }}>
    <SectionLabel>{label}</SectionLabel>
    <div
      style={{
        marginTop: theme.space[2],
        fontFamily: theme.fonts.heading,
        fontSize: 32,
        fontWeight: theme.fontWeight.bold,
        color: theme.colors.ink,
        lineHeight: 1,
      }}
    >
      {value}
    </div>
    {sub ? (
      <div style={{ marginTop: 4, fontSize: 12, color: theme.colors.muted }}>{sub}</div>
    ) : null}
  </Card>
)

const RecommendationMini: React.FC<{ item: LatestRecommendationCompany }> = ({ item }) => (
  <div
    style={{
      display: 'grid',
      gridTemplateColumns: '28px 1fr 60px',
      gap: theme.space[3],
      alignItems: 'center',
      padding: `${theme.space[3]}px 0`,
      borderBottom: `1px solid ${theme.colors.border}`,
    }}
  >
    <span style={{ color: theme.colors.muted, fontFamily: theme.fonts.mono, fontSize: 12 }}>
      #{item.rank_position}
    </span>
    <span>
      <div style={{ fontWeight: theme.fontWeight.semibold, fontSize: 15, color: theme.colors.ink }}>
        {item.company_name}
      </div>
      <div style={{ marginTop: 2, fontSize: 12, color: theme.colors.muted }}>
        {item.industry_name}
        {item.city_name ? ` · ${item.city_name}` : ''}
      </div>
    </span>
    <span
      style={{
        textAlign: 'right',
        fontFamily: theme.fonts.heading,
        fontSize: 22,
        fontWeight: theme.fontWeight.bold,
        color: theme.colors.accentDark,
      }}
    >
      {(item.final_score * 100).toFixed(0)}
    </span>
  </div>
)

const DashboardPage: React.FC = () => {
  const [data, setData] = useState<DashboardSummaryResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const load = async () => {
      setLoading(true)
      setError(null)
      try {
        const payload = await apiFetch<DashboardSummaryResponse>('/students/dashboard-summary')
        setData(payload)
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Unable to load dashboard')
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [])

  if (loading) {
    return (
      <div style={{ display: 'grid', gap: theme.space[5] }}>
        <Skeleton height={80} radius={theme.radii.lg} />
        <div style={{ display: 'flex', gap: theme.space[4] }}>
          <Skeleton height={110} />
          <Skeleton height={110} />
          <Skeleton height={110} />
        </div>
        <Skeleton height={200} radius={theme.radii.lg} />
      </div>
    )
  }
  if (error) return <p style={{ color: theme.colors.danger }}>{error}</p>
  if (!data) return null

  const { profile, quick_stats: stats, latest_recommendation: latest, admin_stats } = data
  const isAdmin = (data.role || '').toLowerCase() === 'admin'
  const firstName = data.user_full_name.split(' ')[0]

  return (
    <div style={{ display: 'grid', gap: theme.space[5] }}>
      {/* ---------- HERO ---------- */}
      <section
        style={{
          display: 'grid',
          gridTemplateColumns: 'minmax(0, 1fr) auto',
          gap: theme.space[5],
          alignItems: 'flex-end',
          paddingBottom: theme.space[3],
          borderBottom: `1px solid ${theme.colors.border}`,
        }}
      >
        <div>
          <SectionLabel>Welcome back</SectionLabel>
          <Heading level="display" style={{ marginTop: theme.space[2] }}>
            {firstName}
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
            {isAdmin
              ? 'Manage the SIWES placement platform, model freshness, company directory, survey ingestion.'
              : 'Your personalised SIWES placement workspace. Build out your profile to sharpen every recommendation we make.'}
          </p>
        </div>
        <div style={{ textAlign: 'right' }}>
          <SectionLabel>Profile completeness</SectionLabel>
          <div
            style={{
              fontFamily: theme.fonts.heading,
              fontSize: 56,
              fontWeight: theme.fontWeight.bold,
              color: theme.colors.ink,
              lineHeight: 1,
              marginTop: 4,
            }}
          >
            {profile.completeness_percent}
            <span style={{ fontSize: 24, color: theme.colors.muted, marginLeft: 4 }}>%</span>
          </div>
        </div>
      </section>

      {/* ---------- STATS ---------- */}
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: theme.space[3] }}>
        <StatTile
          label="Companies"
          value={stats.marketplace_company_count}
          sub="in marketplace"
        />
        <StatTile label="Bookmarks" value={stats.bookmark_count} />
        <StatTile label="Recommendations run" value={stats.history_session_count} />
        {isAdmin && admin_stats ? (
          <StatTile
            label="Training data"
            value={admin_stats.historical_placement_count}
            sub="historical placements"
          />
        ) : null}
      </div>

      {/* ---------- TWO-COLUMN BODY ---------- */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: '2fr 3fr',
          gap: theme.space[5],
        }}
      >
        {/* Profile completeness */}
        <Card padding={5} elevation="subtle">
          <SectionLabel>Next steps</SectionLabel>
          <Heading level="h2" style={{ marginTop: theme.space[1] }}>
            Sharpen your profile
          </Heading>
          <ProgressBar percent={profile.completeness_percent} />

          {profile.missing.length > 0 ? (
            <ul
              style={{
                margin: `${theme.space[4]}px 0 0`,
                paddingLeft: 18,
                color: theme.colors.slate,
                fontSize: 14,
                lineHeight: theme.lineHeight.relaxed,
              }}
            >
              {profile.missing.slice(0, 5).map((tip) => (
                <li key={tip}>{tip}</li>
              ))}
            </ul>
          ) : (
            <p
              style={{
                margin: `${theme.space[4]}px 0 0`,
                color: theme.colors.success,
                fontWeight: theme.fontWeight.semibold,
              }}
            >
              All set, your profile is fully completed.
            </p>
          )}

          <div style={{ display: 'flex', gap: theme.space[2], marginTop: theme.space[5], flexWrap: 'wrap' }}>
            <Link to="/profile" style={{ textDecoration: 'none' }}>
              <ActionButton label={profile.has_profile ? 'Update profile' : 'Start profile'} />
            </Link>
            <Link to="/recommendations" style={{ textDecoration: 'none' }}>
              <ActionButton variant="secondary" label="Generate recommendations" />
            </Link>
          </div>
        </Card>

        {/* Latest recommendation */}
        <Card padding={5} elevation="subtle">
          <SectionLabel>Latest recommendation</SectionLabel>
          <Heading level="h2" style={{ marginTop: theme.space[1] }}>
            {latest ? `Top picks for you` : 'No recommendations yet'}
          </Heading>

          {latest ? (
            <>
              <p
                style={{
                  marginTop: theme.space[2],
                  fontSize: 13,
                  color: theme.colors.muted,
                }}
              >
                Strategy: <strong>{latest.recommendation_strategy}</strong> · Session #{latest.session_id}
              </p>
              <div style={{ marginTop: theme.space[3] }}>
                {latest.top_companies.length === 0 ? (
                  <p style={{ color: theme.colors.muted, fontSize: 13 }}>
                    The latest session returned no results.
                  </p>
                ) : (
                  latest.top_companies.map((c) => <RecommendationMini key={c.company_id} item={c} />)
                )}
              </div>
              <div style={{ display: 'flex', gap: theme.space[3], marginTop: theme.space[4], flexWrap: 'wrap', alignItems: 'center' }}>
                <Link to="/recommendations" style={{ textDecoration: 'none' }}>
                  <ActionButton label="Re-run recommendations" />
                </Link>
                <Link
                  to="/history"
                  style={{
                    color: theme.colors.accent,
                    textDecoration: 'none',
                    fontWeight: theme.fontWeight.semibold,
                    fontSize: 13,
                  }}
                >
                  Full history →
                </Link>
              </div>
            </>
          ) : (
            <>
              <p
                style={{
                  marginTop: theme.space[3],
                  color: theme.colors.slate,
                  fontSize: 14,
                  lineHeight: theme.lineHeight.base,
                }}
              >
                Build out your profile and run your first recommendation. You'll see your top
                matches here on every future visit.
              </p>
              <div style={{ marginTop: theme.space[4] }}>
                <Link to="/recommendations" style={{ textDecoration: 'none' }}>
                  <ActionButton label="Generate now" />
                </Link>
              </div>
            </>
          )}
        </Card>
      </div>

      {/* ---------- ADMIN ---------- */}
      {isAdmin && admin_stats ? (
        <Card padding={5} elevation="subtle">
          <div
            style={{
              display: 'flex',
              alignItems: 'flex-start',
              justifyContent: 'space-between',
              gap: theme.space[4],
              flexWrap: 'wrap',
            }}
          >
            <div>
              <SectionLabel>Model snapshot</SectionLabel>
              <Heading level="h2" style={{ marginTop: theme.space[1] }}>
                Production model
              </Heading>
            </div>
            <Link to="/admin/ml" style={{ textDecoration: 'none' }}>
              <ActionButton variant="secondary" label="Open model panel" />
            </Link>
          </div>

          <div
            style={{
              display: 'flex',
              flexWrap: 'wrap',
              gap: theme.space[4],
              marginTop: theme.space[4],
            }}
          >
            <div>
              <SectionLabel>In production</SectionLabel>
              <div
                style={{
                  marginTop: 4,
                  fontFamily: theme.fonts.heading,
                  fontSize: 20,
                  fontWeight: theme.fontWeight.semibold,
                }}
              >
                {admin_stats.model_chosen_name === 'random_forest'
                  ? 'Random Forest'
                  : admin_stats.model_chosen_name === 'logistic_regression'
                  ? 'Logistic Regression'
                  : 'Not yet trained'}
              </div>
            </div>
            {admin_stats.model_f1 != null ? (
              <div>
                <SectionLabel>F1 score</SectionLabel>
                <div
                  style={{
                    marginTop: 4,
                    fontFamily: theme.fonts.heading,
                    fontSize: 20,
                    fontWeight: theme.fontWeight.semibold,
                  }}
                >
                  {(admin_stats.model_f1 * 100).toFixed(1)}%
                </div>
              </div>
            ) : null}
            {admin_stats.model_trained_at ? (
              <div>
                <SectionLabel>Last trained</SectionLabel>
                <div
                  style={{
                    marginTop: 4,
                    fontFamily: theme.fonts.heading,
                    fontSize: 20,
                    fontWeight: theme.fontWeight.semibold,
                  }}
                >
                  {new Date(admin_stats.model_trained_at).toLocaleDateString(undefined, {
                    month: 'short', day: 'numeric', year: 'numeric',
                  })}
                </div>
              </div>
            ) : null}
            <div>
              <SectionLabel>Status</SectionLabel>
              <div style={{ marginTop: 6 }}>
                <Chip variant={admin_stats.model_chosen_name ? 'success' : 'neutral'} size="sm">
                  {admin_stats.model_chosen_name ? 'Live' : 'Not trained'}
                </Chip>
              </div>
            </div>
            <div>
              <SectionLabel>Historical placements</SectionLabel>
              <div
                style={{
                  marginTop: 4,
                  fontFamily: theme.fonts.heading,
                  fontSize: 20,
                  fontWeight: theme.fontWeight.semibold,
                }}
              >
                {admin_stats.historical_placement_count}
              </div>
            </div>
          </div>
        </Card>
      ) : null}
    </div>
  )
}

export default DashboardPage
