// This is where admins look at how the machine learning model is
// doing. It shows the scores for both the Random Forest (the one
// we actually use) and the Logistic Regression (kept around as a
// simpler baseline to compare against). The admin can hit Retrain
// to teach the model again from scratch, or upload a fresh batch
// of survey responses as a CSV file to add to the training data.
import React, { useEffect, useRef, useState } from 'react'
import {
  apiFetch,
  CSVImportResponse,
  MLMetricsResponse,
  MLModelMetrics,
  MLRetrainResponse,
} from '../services/api'
import { ActionButton } from '../components/ActionButton'
import { Card } from '../components/Card'
import { Chip } from '../components/Chip'
import { EmptyState } from '../components/EmptyState'
import { Heading } from '../components/Heading'
import { SectionLabel } from '../components/SectionLabel'
import { Skeleton } from '../components/Skeleton'
import { theme } from '../theme'

const MetricStat: React.FC<{
  label: string
  value: number
  highlight?: boolean
  suffix?: string
}> = ({ label, value, highlight, suffix }) => (
  <div>
    <SectionLabel>{label}</SectionLabel>
    <div
      style={{
        marginTop: 4,
        fontFamily: theme.fonts.heading,
        fontSize: highlight ? 28 : 22,
        fontWeight: theme.fontWeight.bold,
        color: highlight ? theme.colors.accent : theme.colors.ink,
        lineHeight: 1,
      }}
    >
      {(value * 100).toFixed(1)}%
      {suffix ? (
        <span style={{ fontSize: 12, color: theme.colors.muted, fontWeight: theme.fontWeight.regular, marginLeft: 4 }}>
          {suffix}
        </span>
      ) : null}
    </div>
  </div>
)

const FeatureImportance: React.FC<{ values: Record<string, number> }> = ({ values }) => {
  const entries = Object.entries(values).sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]))
  const max = Math.max(...entries.map(([, v]) => Math.abs(v)), 0.001)
  return (
    <div style={{ display: 'grid', gap: 6 }}>
      {entries.map(([feature, weight]) => {
        const pct = (Math.abs(weight) / max) * 100
        const negative = weight < 0
        return (
          <div
            key={feature}
            style={{
              display: 'grid',
              gridTemplateColumns: '160px minmax(0, 1fr) 60px',
              gap: theme.space[3],
              alignItems: 'center',
              fontSize: 12,
              color: theme.colors.slate,
            }}
          >
            <span>{feature}</span>
            <div
              style={{
                height: 8,
                background: theme.colors.surfaceSunken,
                borderRadius: theme.radii.full,
                overflow: 'hidden',
              }}
            >
              <div
                style={{
                  width: `${pct}%`,
                  height: '100%',
                  background: negative ? theme.colors.danger : theme.colors.accent,
                  transition: `width ${theme.motion.slow}`,
                }}
              />
            </div>
            <span style={{ fontSize: 11, color: theme.colors.muted, textAlign: 'right', fontFamily: theme.fonts.mono }}>
              {weight.toFixed(3)}
            </span>
          </div>
        )
      })}
    </div>
  )
}

const MetricBlock: React.FC<{
  title: string
  metrics: MLModelMetrics
  isProduction: boolean
}> = ({ title, metrics, isProduction }) => (
  <Card padding={4} elevation={isProduction ? 'raised' : 'subtle'} accent={isProduction}>
    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', gap: 8 }}>
      <Heading level="h3">{title}</Heading>
      {isProduction ? <Chip variant="accent" size="sm">In production</Chip> : null}
    </div>

    <div
      style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(110px, 1fr))',
        gap: theme.space[4],
        marginTop: theme.space[4],
      }}
    >
      <MetricStat label="Accuracy" value={metrics.accuracy} />
      <MetricStat label="Precision" value={metrics.precision} />
      <MetricStat label="Recall" value={metrics.recall} />
      <MetricStat label="F1" value={metrics.f1} highlight />
      {metrics.roc_auc != null ? <MetricStat label="ROC-AUC" value={metrics.roc_auc} /> : null}
      {metrics.cv_f1_mean != null ? (
        <MetricStat
          label="CV F1 (5-fold)"
          value={metrics.cv_f1_mean}
          suffix={metrics.cv_f1_std != null ? `± ${(metrics.cv_f1_std * 100).toFixed(1)}%` : ''}
        />
      ) : null}
    </div>

    {Object.keys(metrics.feature_importance).length > 0 ? (
      <div style={{ marginTop: theme.space[5] }}>
        <SectionLabel>Feature importance</SectionLabel>
        <div style={{ marginTop: theme.space[2] }}>
          <FeatureImportance values={metrics.feature_importance} />
        </div>
      </div>
    ) : null}
  </Card>
)

const AdminMLPage: React.FC = () => {
  const [metrics, setMetrics] = useState<MLMetricsResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [retraining, setRetraining] = useState(false)
  const [status, setStatus] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const [importing, setImporting] = useState(false)
  const [importResult, setImportResult] = useState<CSVImportResponse | null>(null)
  const [importError, setImportError] = useState<string | null>(null)
  const [replaceDuplicates, setReplaceDuplicates] = useState(false)
  const fileInputRef = useRef<HTMLInputElement | null>(null)

  const loadMetrics = async () => {
    setLoading(true)
    setError(null)
    try {
      const data = await apiFetch<MLMetricsResponse>('/admin/ml/metrics')
      setMetrics(data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load metrics')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { loadMetrics() }, [])

  const handleRetrain = async () => {
    setRetraining(true); setStatus(null); setError(null)
    try {
      const data = await apiFetch<MLRetrainResponse>('/admin/ml/retrain', { method: 'POST' })
      setMetrics(data.metrics); setStatus(data.message)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Retrain failed')
    } finally {
      setRetraining(false)
    }
  }

  const handleImport = async (file: File) => {
    setImporting(true); setImportError(null); setImportResult(null)
    try {
      const csvText = await file.text()
      const data = await apiFetch<CSVImportResponse>(
        '/admin/historical-placements/import-csv',
        {
          method: 'POST',
          body: JSON.stringify({ csv_text: csvText, replace_duplicates: replaceDuplicates }),
        },
      )
      setImportResult(data)
    } catch (err) {
      setImportError(err instanceof Error ? err.message : 'CSV import failed')
    } finally {
      setImporting(false)
      if (fileInputRef.current) fileInputRef.current.value = ''
    }
  }

  if (loading) {
    return (
      <div style={{ display: 'grid', gap: theme.space[5] }}>
        <Skeleton height={80} />
        <Skeleton height={240} radius={theme.radii.lg} />
        <Skeleton height={240} radius={theme.radii.lg} />
      </div>
    )
  }

  if (error && !metrics) {
    return (
      <Card>
        <EmptyState
          title="The model has not been trained yet"
          description={error}
          action={
            <ActionButton
              label={retraining ? 'Training…' : 'Train model now'}
              onClick={handleRetrain}
            />
          }
        />
      </Card>
    )
  }

  if (!metrics) return null

  const lrIsProd = metrics.chosen_model === 'logistic_regression'
  const rfIsProd = metrics.chosen_model === 'random_forest'

  return (
    <div style={{ display: 'grid', gap: theme.space[5] }}>
      <header
        style={{
          paddingBottom: theme.space[3],
          borderBottom: `1px solid ${theme.colors.border}`,
        }}
      >
        <SectionLabel>Admin · model</SectionLabel>
        <Heading level="display" style={{ marginTop: theme.space[2] }}>
          Recommendation model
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
          Production model:{' '}
          <strong style={{ color: theme.colors.ink }}>
            {metrics.chosen_model === 'random_forest' ? 'Random Forest' : 'Logistic Regression'}
          </strong>
          {' · Trained '}
          {new Date(metrics.trained_at).toLocaleString()}{' · '}
          {metrics.samples_total} samples
          {metrics.samples_dropped_unresolved_company
            ? ` (${metrics.samples_dropped_unresolved_company} dropped)`
            : ''}
          .
        </p>
      </header>

      <Card padding={4} elevation="subtle">
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: theme.space[3], alignItems: 'center' }}>
          <ActionButton
            label={retraining ? 'Retraining…' : 'Retrain model'}
            onClick={handleRetrain}
            disabled={retraining}
            loading={retraining}
          />
          <ActionButton variant="secondary" label="Refresh metrics" onClick={loadMetrics} />
          {status ? (
            <span style={{ fontSize: 13, color: theme.colors.accentDark, fontWeight: theme.fontWeight.semibold }}>
              {status}
            </span>
          ) : null}
          {error ? (
            <span style={{ fontSize: 13, color: theme.colors.danger, fontWeight: theme.fontWeight.semibold }}>
              {error}
            </span>
          ) : null}
        </div>
      </Card>

      <section>
        <SectionLabel>Side-by-side comparison</SectionLabel>
        <Heading level="h2" style={{ marginTop: 4, marginBottom: theme.space[4] }}>
          Logistic Regression vs Random Forest
        </Heading>
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(380px, 1fr))',
            gap: theme.space[4],
          }}
        >
          <MetricBlock
            title="Logistic Regression (baseline)"
            metrics={metrics.logistic_regression}
            isProduction={lrIsProd}
          />
          <MetricBlock
            title="Random Forest"
            metrics={metrics.random_forest}
            isProduction={rfIsProd}
          />
        </div>
      </section>

      <Card padding={5} elevation="subtle">
        <SectionLabel>Training set</SectionLabel>
        <Heading level="h2" style={{ marginTop: 4 }}>Class distribution</Heading>
        <p style={{ marginTop: theme.space[2], color: theme.colors.slate, fontSize: 14 }}>
          Successful vs unsuccessful placements in the historical dataset.
        </p>
        <div style={{ display: 'flex', gap: theme.space[5], marginTop: theme.space[4], flexWrap: 'wrap' }}>
          {Object.entries(metrics.class_distribution).map(([label, count]) => (
            <div key={label}>
              <SectionLabel>
                {label === '1' ? 'Successful' : label === '0' ? 'Unsuccessful' : `Class ${label}`}
              </SectionLabel>
              <div
                style={{
                  marginTop: 4,
                  fontFamily: theme.fonts.heading,
                  fontSize: 28,
                  fontWeight: theme.fontWeight.bold,
                  color: theme.colors.ink,
                }}
              >
                {count}
              </div>
            </div>
          ))}
        </div>
      </Card>

      <Card padding={5} elevation="subtle">
        <SectionLabel>Survey ingest</SectionLabel>
        <Heading level="h2" style={{ marginTop: 4 }}>Import survey responses</Heading>
        <p
          style={{
            marginTop: theme.space[2],
            maxWidth: 620,
            color: theme.colors.slate,
            fontSize: 14,
            lineHeight: theme.lineHeight.relaxed,
          }}
        >
          Drop a Google Forms CSV export to add new historical placements. Rows
          naming companies that aren't in the directory are still saved, they'll
          start contributing to training once you add the company.
        </p>

        <div style={{ marginTop: theme.space[4], display: 'grid', gap: theme.space[3], maxWidth: 720 }}>
          <label
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: 8,
              fontSize: 13,
              color: theme.colors.slate,
              fontWeight: theme.fontWeight.medium,
            }}
          >
            <input
              type="checkbox"
              checked={replaceDuplicates}
              onChange={() => setReplaceDuplicates((p) => !p)}
              style={{ accentColor: theme.colors.accent }}
            />
            Replace duplicates (same department + company + submission timestamp)
          </label>
          <input
            ref={fileInputRef}
            type="file"
            accept=".csv,text/csv"
            disabled={importing}
            onChange={(e) => {
              const file = e.target.files?.[0]
              if (file) handleImport(file)
            }}
            style={{
              fontSize: 13,
              padding: '8px 0',
              color: theme.colors.slate,
            }}
          />
          {importing ? (
            <p style={{ color: theme.colors.muted, fontSize: 13 }}>Uploading and parsing…</p>
          ) : null}
          {importError ? (
            <p style={{ color: theme.colors.danger, fontSize: 13, fontWeight: theme.fontWeight.semibold }}>
              {importError}
            </p>
          ) : null}

          {importResult ? (
            <Card padding={4} elevation="subtle" style={{ background: theme.colors.surfaceSunken }}>
              <Heading level="h3">{importResult.message}</Heading>
              <p style={{ marginTop: theme.space[2], fontSize: 13, color: theme.colors.muted }}>
                Inserted <strong style={{ color: theme.colors.ink }}>{importResult.inserted}</strong>
                {' · '}Skipped <strong style={{ color: theme.colors.ink }}>{importResult.skipped}</strong>
                {' · '}Total seen {importResult.total_rows_seen}
                {' · '}Successful among inserted {importResult.success_label_inserted}
              </p>

              {importResult.warnings.length > 0 ? (
                <details style={{ marginTop: theme.space[3] }}>
                  <summary
                    style={{
                      cursor: 'pointer',
                      color: theme.colors.warning,
                      fontWeight: theme.fontWeight.semibold,
                      fontSize: 13,
                    }}
                  >
                    {importResult.warnings.length} warning
                    {importResult.warnings.length === 1 ? '' : 's'} (rows saved but unlinked)
                  </summary>
                  <ul style={{ margin: '8px 0 0', paddingLeft: 18, fontSize: 12, color: theme.colors.slate }}>
                    {importResult.warnings.slice(0, 30).map((w) => (
                      <li key={`w-${w.row_index}`}>Row {w.row_index}: {w.reason}</li>
                    ))}
                  </ul>
                </details>
              ) : null}

              {importResult.errors.length > 0 ? (
                <details open style={{ marginTop: theme.space[3] }}>
                  <summary
                    style={{
                      cursor: 'pointer',
                      color: theme.colors.danger,
                      fontWeight: theme.fontWeight.semibold,
                      fontSize: 13,
                    }}
                  >
                    {importResult.errors.length} error
                    {importResult.errors.length === 1 ? '' : 's'} (rows rejected)
                  </summary>
                  <ul style={{ margin: '8px 0 0', paddingLeft: 18, fontSize: 12, color: theme.colors.slate }}>
                    {importResult.errors.slice(0, 30).map((e) => (
                      <li key={`e-${e.row_index}`}>Row {e.row_index}: {e.reason}</li>
                    ))}
                  </ul>
                </details>
              ) : null}

              {importResult.inserted > 0 ? (
                <div style={{ marginTop: theme.space[4] }}>
                  <ActionButton
                    label={retraining ? 'Retraining…' : 'Retrain model now to use these rows'}
                    onClick={handleRetrain}
                    disabled={retraining}
                    loading={retraining}
                  />
                </div>
              ) : null}
            </Card>
          ) : null}
        </div>
      </Card>
    </div>
  )
}

export default AdminMLPage
