import React, { useState } from 'react'
import {
  apiFetch,
  RecommendationItem,
  RecommendationResponse,
  StrategyComparisonResponse,
} from '../services/api'
import { ActionButton } from '../components/ActionButton'
import { Card } from '../components/Card'
import { Chip } from '../components/Chip'
import { Heading } from '../components/Heading'
import { SectionLabel } from '../components/SectionLabel'
import { EmptyState } from '../components/EmptyState'
import { theme } from '../theme'

/*
 * RecommendationsPage, editorial layout.
 *
 *   • Toolbar at the top: strategy picker, strict-location toggle, big
 *     Generate button. Sticky to the page top so the user can re-run as
 *     they scroll.
 *   • Hero cards (top 5) use a two-column layout: company name in serif
 *     on the left, big score on the right. Sub-scores read like a row of
 *     pills. Highlights render as proper editorial prose.
 *   • Strong matches (6-10) and other matches (11+) progressively
 *     compress.
 *   • Strategy comparison renders as a 3-column comparison table at the
 *     bottom, same data, but the rank-1 entries align horizontally so
 *     you can read across.
 */

const ScorePill: React.FC<{ label: string; score: number; emphasis?: boolean }> = ({
  label,
  score,
  emphasis,
}) => (
  <Chip variant={emphasis ? 'accent' : 'neutral'} size="sm">
    <span style={{ fontWeight: theme.fontWeight.medium, color: emphasis ? theme.colors.accentDark : theme.colors.muted }}>
      {label}
    </span>
    <span style={{ marginLeft: 6, fontFamily: theme.fonts.mono }}>
      {(score * 100).toFixed(0)}
    </span>
  </Chip>
)

const StipendChip: React.FC<{ item: RecommendationItem }> = ({ item }) => {
  if (item.pays_stipend) {
    return (
      <Chip variant="success" size="sm">
        {item.stipend_amount_naira
          ? `₦${item.stipend_amount_naira.toLocaleString()} / month`
          : 'Paid'}
      </Chip>
    )
  }
  return <Chip variant="neutral" size="sm">Unpaid</Chip>
}

const VerifiedChip: React.FC<{ verified: boolean }> = ({ verified }) =>
  verified ? <Chip variant="warning" size="sm">Verified SIWES</Chip> : null

const HeroCard: React.FC<{ item: RecommendationItem }> = ({ item }) => (
  <Card padding={6} elevation="raised" interactive>
    <div
      style={{
        display: 'grid',
        gridTemplateColumns: 'minmax(0, 1fr) auto',
        gap: theme.space[5],
        alignItems: 'flex-start',
      }}
    >
      <div>
        <SectionLabel>#{item.rank_position} match</SectionLabel>
        <Heading level="h1" style={{ marginTop: 6 }}>
          {item.company_name}
        </Heading>
        <p
          style={{
            marginTop: theme.space[2],
            color: theme.colors.muted,
            fontSize: 14,
          }}
        >
          {item.industry_name} · {item.company_type}
          {item.city_name ? ` · ${item.city_name}, ${item.city_state}` : ''}
        </p>

        {item.description ? (
          <p
            style={{
              marginTop: theme.space[4],
              color: theme.colors.slate,
              fontSize: 15,
              lineHeight: theme.lineHeight.relaxed,
              maxWidth: 620,
            }}
          >
            {item.description}
          </p>
        ) : null}

        <div
          style={{
            display: 'flex',
            flexWrap: 'wrap',
            gap: theme.space[2],
            marginTop: theme.space[4],
          }}
        >
          <ScorePill label="Content" score={item.similarity_score} emphasis />
          <ScorePill label="ML" score={item.ml_score} />
          <ScorePill label="Industry" score={item.industry_score} />
          <ScorePill label="Location" score={item.location_score} />
        </div>

        {item.highlights.length > 0 ? (
          <ul
            style={{
              margin: `${theme.space[4]}px 0 0`,
              paddingLeft: 18,
              color: theme.colors.slate,
              fontSize: 14,
              lineHeight: theme.lineHeight.relaxed,
            }}
          >
            {item.highlights.map((h) => (
              <li key={h} style={{ marginBottom: 4 }}>{h}</li>
            ))}
          </ul>
        ) : null}

        {item.website_url ? (
          <p style={{ margin: `${theme.space[4]}px 0 0`, fontSize: 13 }}>
            <a
              href={item.website_url}
              target="_blank"
              rel="noreferrer"
              style={{
                color: theme.colors.accent,
                textDecoration: 'none',
                fontWeight: theme.fontWeight.semibold,
              }}
            >
              Visit company website →
            </a>
          </p>
        ) : null}
      </div>

      <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end', gap: theme.space[2] }}>
        <div
          style={{
            fontFamily: theme.fonts.heading,
            fontSize: 56,
            fontWeight: theme.fontWeight.bold,
            color: theme.colors.accent,
            lineHeight: 1,
            letterSpacing: theme.letterSpacing.tight,
          }}
        >
          {(item.final_score * 100).toFixed(0)}
        </div>
        <SectionLabel>Out of 100</SectionLabel>
        <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', justifyContent: 'flex-end', marginTop: theme.space[3] }}>
          <VerifiedChip verified={item.verified} />
          <StipendChip item={item} />
        </div>
      </div>
    </div>
  </Card>
)

const MediumCard: React.FC<{ item: RecommendationItem }> = ({ item }) => (
  <Card padding={4} elevation="subtle" interactive>
    <div
      style={{
        display: 'grid',
        gridTemplateColumns: 'minmax(0, 1fr) auto',
        gap: theme.space[3],
        alignItems: 'flex-start',
      }}
    >
      <div>
        <SectionLabel>#{item.rank_position}</SectionLabel>
        <Heading level="h3" style={{ marginTop: 4 }}>
          {item.company_name}
        </Heading>
        <p style={{ margin: '4px 0 0', color: theme.colors.muted, fontSize: 13 }}>
          {item.industry_name}
          {item.city_name ? ` · ${item.city_name}` : ''}
        </p>
        <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', marginTop: theme.space[3] }}>
          <ScorePill label="Content" score={item.similarity_score} emphasis />
          <ScorePill label="ML" score={item.ml_score} />
          <ScorePill label="Industry" score={item.industry_score} />
          <ScorePill label="Location" score={item.location_score} />
          <StipendChip item={item} />
        </div>
      </div>
      <div
        style={{
          textAlign: 'right',
          fontFamily: theme.fonts.heading,
          fontSize: 30,
          fontWeight: theme.fontWeight.bold,
          color: theme.colors.accent,
          lineHeight: 1,
        }}
      >
        {(item.final_score * 100).toFixed(0)}
      </div>
    </div>
  </Card>
)

const CompactRow: React.FC<{ item: RecommendationItem }> = ({ item }) => (
  <div
    style={{
      display: 'grid',
      gridTemplateColumns: '40px minmax(0, 1fr) auto 60px',
      gap: theme.space[3],
      alignItems: 'center',
      padding: `${theme.space[3]}px ${theme.space[4]}px`,
      borderBottom: `1px solid ${theme.colors.border}`,
      fontSize: 14,
    }}
  >
    <span style={{ color: theme.colors.muted, fontFamily: theme.fonts.mono, fontSize: 12 }}>
      #{item.rank_position}
    </span>
    <div>
      <div style={{ fontWeight: theme.fontWeight.semibold, color: theme.colors.ink }}>
        {item.company_name}
      </div>
      <div style={{ fontSize: 12, color: theme.colors.muted, marginTop: 1 }}>
        {item.industry_name}
        {item.city_name ? ` · ${item.city_name}` : ''}
      </div>
    </div>
    <StipendChip item={item} />
    <span
      style={{
        textAlign: 'right',
        fontFamily: theme.fonts.heading,
        fontWeight: theme.fontWeight.bold,
        color: theme.colors.accent,
      }}
    >
      {(item.final_score * 100).toFixed(0)}
    </span>
  </div>
)

const RecommendationsPage: React.FC = () => {
  // Strategy is locked to the hybrid model. We don't surface a picker, the
  // user shouldn't have to pick a scoring technique. The backend supports the
  // other two for the admin-only comparison view further down the page.
  const STRATEGY = 'hybrid_v1'

  const [strictLocation, setStrictLocation] = useState(false)
  const [recommendations, setRecommendations] = useState<RecommendationResponse | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [showOthers, setShowOthers] = useState(false)

  const [comparison, setComparison] = useState<StrategyComparisonResponse | null>(null)
  const [comparing, setComparing] = useState(false)
  const [comparisonError, setComparisonError] = useState<string | null>(null)
  const [showCompare, setShowCompare] = useState(false)

  const handleGenerate = async () => {
    setLoading(true)
    setError(null)
    setShowOthers(false)
    try {
      const data = await apiFetch<RecommendationResponse>(
        '/students/recommendations/generate',
        {
          method: 'POST',
          body: JSON.stringify({
            strategy: STRATEGY,
            strict_location: strictLocation,
            use_ml_model: true,
          }),
        },
      )
      setRecommendations(data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to generate recommendations')
    } finally {
      setLoading(false)
    }
  }

  const handleCompare = async () => {
    setComparing(true)
    setComparisonError(null)
    try {
      const data = await apiFetch<StrategyComparisonResponse>(
        '/students/recommendations/compare',
        { method: 'POST' },
      )
      setComparison(data)
    } catch (err) {
      setComparisonError(
        err instanceof Error ? err.message : 'Unable to run strategy comparison',
      )
    } finally {
      setComparing(false)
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
        <SectionLabel>Personalised matches</SectionLabel>
        <Heading level="display" style={{ marginTop: theme.space[2] }}>
          Your recommendations
        </Heading>
        <p
          style={{
            marginTop: theme.space[2],
            maxWidth: 640,
            fontSize: 15,
            lineHeight: theme.lineHeight.relaxed,
            color: theme.colors.slate,
          }}
        >
          We score every active company against your profile, then surface the
          best matches with a short explanation of why. Tap Generate to start.
        </p>
      </header>

      {/* ---------- Toolbar ----------
           Strategy is fixed to the hybrid model. We deliberately don't expose
           a picker, the user shouldn't have to think about which scoring
           technique to use, the recommender just picks the best one. The
           strict-location toggle stays because it's a genuine user preference
           (only show companies in my preferred cities). */}
      <Card padding={4} elevation="subtle">
        <div
          style={{
            display: 'flex',
            gap: theme.space[4],
            alignItems: 'center',
            flexWrap: 'wrap',
            justifyContent: 'space-between',
          }}
        >
          <label
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: 10,
              fontSize: 14,
              color: theme.colors.slate,
              fontWeight: theme.fontWeight.medium,
              cursor: 'pointer',
            }}
          >
            <input
              type="checkbox"
              checked={strictLocation}
              onChange={() => setStrictLocation((p) => !p)}
              style={{ accentColor: theme.colors.accent, width: 16, height: 16 }}
            />
            Only show companies in my preferred cities
          </label>
          <ActionButton
            label={loading ? 'Generating…' : 'Generate matches'}
            onClick={handleGenerate}
            disabled={loading}
            loading={loading}
            size="lg"
          />
        </div>
        {error ? (
          <p
            style={{
              marginTop: theme.space[3],
              color: theme.colors.danger,
              fontSize: 14,
              fontWeight: theme.fontWeight.medium,
            }}
          >
            {error}
          </p>
        ) : null}
      </Card>

      {/* ---------- Results ---------- */}
      {recommendations ? (
        <>
          <section style={{ display: 'grid', gap: theme.space[4] }}>
            <div style={{ display: 'flex', alignItems: 'baseline', gap: theme.space[3], flexWrap: 'wrap' }}>
              <SectionLabel>Top matches · {recommendations.top_companies.length}</SectionLabel>
              <span style={{ fontSize: 13, color: theme.colors.muted }}>
                {recommendations.total_candidates} candidates evaluated · model used:{' '}
                <strong style={{ color: theme.colors.ink }}>
                  {recommendations.ml_model_used ? 'yes' : 'no'}
                </strong>{' '}
                · threshold: {(recommendations.score_threshold * 100).toFixed(0)}%
              </span>
            </div>

            {recommendations.top_companies.length === 0 ? (
              <Card>
                <EmptyState
                  title="No matches above the threshold"
                  description="Add more skills, tools or preferences to your profile and try again."
                  action={
                    <ActionButton label="Sharpen profile" onClick={() => (window.location.href = '/profile')} />
                  }
                />
              </Card>
            ) : (
              recommendations.top_companies.map((item) => (
                <HeroCard key={item.company_id} item={item} />
              ))
            )}
          </section>

          {recommendations.strong_matches.length > 0 ? (
            <section style={{ display: 'grid', gap: theme.space[3] }}>
              <SectionLabel>Strong matches · {recommendations.strong_matches.length}</SectionLabel>
              {recommendations.strong_matches.map((item) => (
                <MediumCard key={item.company_id} item={item} />
              ))}
            </section>
          ) : null}

          {recommendations.other_matches.length > 0 ? (
            <Card padding={4} elevation="subtle">
              <div
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  gap: theme.space[3],
                }}
              >
                <div>
                  <SectionLabel>Other compatible · {recommendations.other_matches.length}</SectionLabel>
                  <Heading level="h3" style={{ marginTop: 4 }}>
                    Beyond the top 10
                  </Heading>
                </div>
                <ActionButton
                  variant="secondary"
                  size="sm"
                  label={showOthers ? 'Hide' : 'Show all'}
                  onClick={() => setShowOthers((p) => !p)}
                />
              </div>
              {showOthers ? (
                <div style={{ marginTop: theme.space[4], borderTop: `1px solid ${theme.colors.border}` }}>
                  {recommendations.other_matches.map((item) => (
                    <CompactRow key={item.company_id} item={item} />
                  ))}
                </div>
              ) : null}
            </Card>
          ) : null}
        </>
      ) : null}

      {/* ---------- Compare scoring approaches ----------
           Lives directly under the results as a small CTA card. Clicking the
           toggle fires the comparison API on first expand, so the student
           goes from "I'm curious" to "here's the data" in one click. Keeps
           the main flow simple, but the panel-day comparison is one tap
           away if they want to see content-only vs ML-only side by side. */}
      {recommendations ? (
        <Card padding={4} elevation="subtle">
          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'flex-start',
              gap: theme.space[4],
              flexWrap: 'wrap',
            }}
          >
            <div style={{ maxWidth: 620 }}>
              <SectionLabel>Curious how we got here?</SectionLabel>
              <Heading level="h3" style={{ marginTop: 4 }}>
                Compare with content-only and ML-only
              </Heading>
              <p
                style={{
                  marginTop: theme.space[2],
                  fontSize: 14,
                  lineHeight: theme.lineHeight.relaxed,
                  color: theme.colors.slate,
                }}
              >
                The matches above blend content similarity, machine learning,
                industry fit and location fit. See what each technique would
                surface on its own, side by side with the hybrid view.
              </p>
            </div>
            <ActionButton
              variant="secondary"
              label={
                comparing
                  ? 'Running…'
                  : showCompare
                    ? 'Hide comparison'
                    : comparison
                      ? 'Show comparison'
                      : 'Compare scoring'
              }
              onClick={() => {
                if (!comparison && !comparing) {
                  handleCompare()
                }
                setShowCompare((p) => !p)
              }}
              disabled={comparing}
              loading={comparing}
            />
          </div>

        {comparisonError && showCompare ? (
          <p style={{ color: theme.colors.danger, marginTop: theme.space[3] }}>{comparisonError}</p>
        ) : null}

        {showCompare && comparison ? (
          <div
            style={{
              marginTop: theme.space[5],
              display: 'grid',
              gap: theme.space[4],
            }}
          >
            <div
              style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))',
                gap: theme.space[4],
              }}
            >
              {comparison.strategies.map((col) => {
                const isHybrid = col.strategy === 'hybrid_v1'
                return (
                  <Card
                    key={col.strategy}
                    padding={4}
                    elevation={isHybrid ? 'raised' : 'subtle'}
                    accent={isHybrid}
                  >
                    <div
                      style={{
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'baseline',
                        gap: 8,
                        flexWrap: 'wrap',
                      }}
                    >
                      <Heading level="h3">{col.label}</Heading>
                      {isHybrid ? <Chip variant="accent" size="sm">Recommended</Chip> : null}
                    </div>
                    <p
                      style={{
                        marginTop: 6,
                        fontSize: 11,
                        color: theme.colors.muted,
                        letterSpacing: theme.letterSpacing.label,
                        textTransform: 'uppercase',
                      }}
                    >
                      {col.weight_summary}
                    </p>

                    {col.top_5.length === 0 ? (
                      <p style={{ marginTop: theme.space[3], fontSize: 13, color: theme.colors.muted }}>
                        No matches above the threshold.
                      </p>
                    ) : (
                      <ol style={{ margin: `${theme.space[3]}px 0 0`, padding: 0, listStyle: 'none' }}>
                        {col.top_5.map((item) => (
                          <li
                            key={item.company_id}
                            style={{
                              display: 'grid',
                              gridTemplateColumns: '22px minmax(0, 1fr) 40px',
                              gap: 6,
                              alignItems: 'center',
                              padding: '6px 0',
                              borderTop: `1px solid ${theme.colors.border}`,
                              fontSize: 13,
                            }}
                          >
                            <span style={{ color: theme.colors.muted, fontFamily: theme.fonts.mono, fontSize: 11 }}>
                              #{item.rank_position}
                            </span>
                            <div>
                              <div style={{ color: theme.colors.ink, fontWeight: theme.fontWeight.semibold }}>
                                {item.company_name}
                              </div>
                              <div style={{ fontSize: 11, color: theme.colors.muted, marginTop: 1 }}>
                                {item.industry_name}
                              </div>
                            </div>
                            <span
                              style={{
                                textAlign: 'right',
                                color: theme.colors.accent,
                                fontWeight: theme.fontWeight.bold,
                                fontFamily: theme.fonts.heading,
                              }}
                            >
                              {(item.final_score * 100).toFixed(0)}
                            </span>
                          </li>
                        ))}
                      </ol>
                    )}
                  </Card>
                )
              })}
            </div>

            <Card padding={4} elevation="subtle" style={{ background: theme.colors.surfaceSunken }}>
              <SectionLabel>What this tells us</SectionLabel>
              <p
                style={{
                  marginTop: theme.space[2],
                  color: theme.colors.slate,
                  fontSize: 14,
                  lineHeight: theme.lineHeight.relaxed,
                }}
              >
                {comparison.hybrid_unique_company_names.length > 0 ? (
                  <>
                    The hybrid strategy surfaces{' '}
                    <strong>{comparison.hybrid_unique_company_names.length}</strong> compan
                    {comparison.hybrid_unique_company_names.length === 1 ? 'y' : 'ies'} in
                    its top 5 that neither single-technique strategy picks:{' '}
                    <em>{comparison.hybrid_unique_company_names.join(', ')}</em>. That's
                    the effect of combining content, ML, industry and location signals
                    rather than relying on any one.
                  </>
                ) : (
                  <>
                    All three strategies converged on the same top 5, the signal for
                    your profile is strong and consistent across techniques.
                  </>
                )}
              </p>
            </Card>
          </div>
        ) : null}
      </Card>
      ) : null}
    </div>
  )
}

export default RecommendationsPage
