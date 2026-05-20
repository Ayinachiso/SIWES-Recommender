// This is the Marketplace, basically a big catalogue of every
// company we know about. The student can filter by industry, by
// city, by whether the company pays a stipend, or just type into
// the search box. Each card has a Bookmark button so the student
// can save the ones they like. The difference between this page
// and the Recommendations page: here we just list, we don't rank.
import React, { useEffect, useMemo, useState } from 'react'
import {
  apiFetch,
  BookmarkResponse,
  CityItem,
  DepartmentItem,
  IndustryItem,
  MarketplaceCompany,
  MarketplaceResponse,
} from '../services/api'
import { ActionButton } from '../components/ActionButton'
import { Card } from '../components/Card'
import { Chip } from '../components/Chip'
import { Combobox } from '../components/Combobox'
import { EmptyState } from '../components/EmptyState'
import { Heading } from '../components/Heading'
import { SectionLabel } from '../components/SectionLabel'
import { TextInput } from '../components/TextInput'
import { theme } from '../theme'

/*
 * MarketplacePage, sticky filter sidebar + editorial card grid.
 *
 * The filters live in a left rail that sticks to the page as you scroll
 * the cards. Each filter is a Combobox so you can search rather than
 * scroll. The right column is the card grid with consistent spacing.
 */

type FilterState = {
  search: string
  industryId: string
  cityId: string
  departmentId: string
  companyType: string
  verified: '' | 'true' | 'false'
  paysStipend: '' | 'true' | 'false'
}

const initialFilters: FilterState = {
  search: '',
  industryId: '',
  cityId: '',
  departmentId: '',
  companyType: '',
  verified: '',
  paysStipend: '',
}

const PAGE_SIZE = 12

const StipendChip: React.FC<{ company: MarketplaceCompany }> = ({ company }) => {
  if (company.pays_stipend) {
    return (
      <Chip variant="success" size="sm">
        {company.stipend_amount_naira
          ? `₦${company.stipend_amount_naira.toLocaleString()} / mo`
          : 'Paid'}
      </Chip>
    )
  }
  return <Chip variant="neutral" size="sm">Unpaid</Chip>
}

const CompanyCard: React.FC<{ company: MarketplaceCompany; onBookmark: () => void }> = ({
  company,
  onBookmark,
}) => (
  <Card padding={5} elevation="subtle" interactive>
    <div
      style={{
        display: 'flex',
        justifyContent: 'space-between',
        gap: theme.space[3],
        alignItems: 'flex-start',
        flexWrap: 'wrap',
      }}
    >
      <div style={{ flex: 1, minWidth: 0 }}>
        <SectionLabel>{company.industry_name}</SectionLabel>
        <Heading level="h2" style={{ marginTop: 4 }}>
          {company.name}
        </Heading>
        <p style={{ margin: `${theme.space[1]}px 0 0`, color: theme.colors.muted, fontSize: 14 }}>
          {company.company_type}
          {company.city_name ? ` · ${company.city_name}, ${company.city_state}` : ''}
        </p>
      </div>
      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', alignItems: 'flex-start' }}>
        {company.verified ? <Chip variant="warning" size="sm">Verified SIWES</Chip> : null}
        <StipendChip company={company} />
      </div>
    </div>

    {company.description ? (
      <p
        style={{
          margin: `${theme.space[4]}px 0 0`,
          color: theme.colors.slate,
          fontSize: 14,
          lineHeight: theme.lineHeight.relaxed,
        }}
      >
        {company.description}
      </p>
    ) : null}

    {company.internship_roles ? (
      <p style={{ margin: `${theme.space[3]}px 0 0`, fontSize: 13, color: theme.colors.muted }}>
        <strong style={{ color: theme.colors.slate, fontWeight: theme.fontWeight.semibold }}>
          Roles offered:
        </strong>{' '}
        {company.internship_roles}
      </p>
    ) : null}

    <div
      style={{
        display: 'flex',
        gap: theme.space[3],
        marginTop: theme.space[4],
        alignItems: 'center',
        flexWrap: 'wrap',
      }}
    >
      <ActionButton label="Bookmark" onClick={onBookmark} size="sm" />
      {company.website_url ? (
        <a
          href={company.website_url}
          target="_blank"
          rel="noreferrer"
          style={{
            color: theme.colors.accent,
            fontSize: 13,
            textDecoration: 'none',
            fontWeight: theme.fontWeight.semibold,
          }}
        >
          Visit website →
        </a>
      ) : null}
    </div>
  </Card>
)

const MarketplacePage: React.FC = () => {
  const [filters, setFilters] = useState<FilterState>(initialFilters)
  const [page, setPage] = useState(0)

  const [departments, setDepartments] = useState<DepartmentItem[]>([])
  const [industries, setIndustries] = useState<IndustryItem[]>([])
  const [cities, setCities] = useState<CityItem[]>([])

  const [companies, setCompanies] = useState<MarketplaceCompany[]>([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [status, setStatus] = useState<string | null>(null)

  useEffect(() => {
    const load = async () => {
      try {
        const [d, i, c] = await Promise.all([
          apiFetch<{ items: DepartmentItem[] }>('/reference/departments', {}, false),
          apiFetch<{ items: IndustryItem[] }>('/reference/industries', {}, false),
          apiFetch<{ items: CityItem[] }>('/reference/cities', {}, false),
        ])
        setDepartments(d.items)
        setIndustries(i.items)
        setCities(c.items)
      } catch {
        // Reference data is optional; filter dropdowns will just have fewer options.
      }
    }
    load()
  }, [])

  const queryString = useMemo(() => {
    const params = new URLSearchParams()
    if (filters.search) params.set('search', filters.search)
    if (filters.industryId) params.set('industry_id', filters.industryId)
    if (filters.cityId) params.set('city_id', filters.cityId)
    if (filters.departmentId) params.set('department_id', filters.departmentId)
    if (filters.companyType) params.set('company_type', filters.companyType)
    if (filters.verified) params.set('verified', filters.verified)
    if (filters.paysStipend) params.set('pays_stipend', filters.paysStipend)
    params.set('skip', String(page * PAGE_SIZE))
    params.set('limit', String(PAGE_SIZE))
    return params.toString()
  }, [filters, page])

  useEffect(() => {
    const loadCompanies = async () => {
      setLoading(true)
      setStatus(null)
      try {
        const data = await apiFetch<MarketplaceResponse>(`/marketplace/companies?${queryString}`)
        setCompanies(data.items)
        setTotal(data.total)
      } catch (err) {
        setStatus(err instanceof Error ? err.message : 'Unable to load marketplace')
      } finally {
        setLoading(false)
      }
    }
    loadCompanies()
  }, [queryString])

  const handleBookmark = async (companyId: number) => {
    setStatus(null)
    try {
      const data = await apiFetch<BookmarkResponse>('/students/bookmarks', {
        method: 'POST',
        body: JSON.stringify({ company_id: companyId }),
      })
      setStatus(data.already_bookmarked ? 'Already bookmarked.' : 'Company bookmarked.')
    } catch (err) {
      setStatus(err instanceof Error ? err.message : 'Bookmark failed')
    }
  }

  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE))
  const activeFilterCount = Object.entries(filters).filter(
    ([k, v]) => k !== 'search' && v !== '' && v !== initialFilters[k as keyof FilterState],
  ).length

  return (
    <div style={{ display: 'grid', gap: theme.space[5] }}>
      <header
        style={{
          paddingBottom: theme.space[3],
          borderBottom: `1px solid ${theme.colors.border}`,
        }}
      >
        <SectionLabel>Browse</SectionLabel>
        <Heading level="display" style={{ marginTop: theme.space[2] }}>
          Company marketplace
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
          The marketplace lists every SIWES-eligible company in our directory.
        </p>
        <p
          style={{
            marginTop: theme.space[2],
            maxWidth: 640,
            fontSize: 15,
            lineHeight: theme.lineHeight.relaxed,
            color: theme.colors.slate,
          }}
        >
          {' '}
          <strong style={{ color: theme.colors.ink }}>{total}</strong> compan
          {total === 1 ? 'y' : 'ies'} match your current selection.
        </p>
      </header>

      <div
        style={{
          display: 'grid',
          gridTemplateColumns: '280px minmax(0, 1fr)',
          gap: theme.space[5],
          alignItems: 'start',
        }}
      >
        {/* ----- Filter sidebar ----- */}
        <aside
          style={{
            position: 'sticky',
            top: 80,
            display: 'grid',
            gap: theme.space[4],
          }}
        >
          <Card padding={4} elevation="subtle">
            <div
              style={{
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'baseline',
              }}
            >
              <SectionLabel>Filters</SectionLabel>
              {activeFilterCount > 0 ? (
                <button
                  type="button"
                  onClick={() => { setFilters(initialFilters); setPage(0) }}
                  style={{
                    background: 'transparent',
                    border: 'none',
                    color: theme.colors.accent,
                    fontSize: 12,
                    cursor: 'pointer',
                    fontWeight: theme.fontWeight.semibold,
                  }}
                >
                  Reset
                </button>
              ) : null}
            </div>

            <div style={{ display: 'grid', gap: theme.space[3], marginTop: theme.space[3] }}>
              <TextInput
                label="Search"
                value={filters.search}
                onChange={(v) => { setPage(0); setFilters({ ...filters, search: v }) }}
                placeholder="Name, role, description"
              />
              <Combobox
                label="Industry"
                options={[{ value: '', label: 'All industries' }, ...industries.map((i) => ({ value: String(i.id), label: i.name }))]}
                value={filters.industryId}
                onChange={(v) => { setPage(0); setFilters({ ...filters, industryId: v }) }}
                placeholder="Search industries…"
              />
              <Combobox
                label="City"
                options={[{ value: '', label: 'All cities' }, ...cities.map((c) => ({ value: String(c.id), label: `${c.name}, ${c.state}` }))]}
                value={filters.cityId}
                onChange={(v) => { setPage(0); setFilters({ ...filters, cityId: v }) }}
                placeholder="Search cities…"
              />
              <Combobox
                label="Department fit"
                options={[{ value: '', label: 'Any department' }, ...departments.map((d) => ({ value: String(d.id), label: d.name }))]}
                value={filters.departmentId}
                onChange={(v) => { setPage(0); setFilters({ ...filters, departmentId: v }) }}
                placeholder="Search departments…"
              />
              <Combobox
                label="Paid placement"
                options={[
                  { value: '', label: 'Either' },
                  { value: 'true', label: 'Paid only' },
                  { value: 'false', label: 'Unpaid only' },
                ]}
                value={filters.paysStipend}
                onChange={(v) => {
                  setPage(0)
                  setFilters({ ...filters, paysStipend: v as FilterState['paysStipend'] })
                }}
              />
              <Combobox
                label="Verified"
                options={[
                  { value: '', label: 'Either' },
                  { value: 'true', label: 'Verified only' },
                  { value: 'false', label: 'Unverified only' },
                ]}
                value={filters.verified}
                onChange={(v) => {
                  setPage(0)
                  setFilters({ ...filters, verified: v as FilterState['verified'] })
                }}
              />
            </div>
            {status ? (
              <p style={{ margin: `${theme.space[3]}px 0 0`, fontSize: 13, color: theme.colors.accent }}>
                {status}
              </p>
            ) : null}
          </Card>
        </aside>

        {/* ----- Results ----- */}
        <section style={{ display: 'grid', gap: theme.space[4] }}>
          {loading ? (
            <p style={{ color: theme.colors.muted }}>Loading companies…</p>
          ) : companies.length === 0 ? (
            <Card>
              <EmptyState
                title="No matches"
                description="Try widening your filters, fewer industries, broader cities, or paid-only off."
              />
            </Card>
          ) : (
            companies.map((c) => (
              <CompanyCard
                key={c.id}
                company={c}
                onBookmark={() => handleBookmark(c.id)}
              />
            ))
          )}

          {total > PAGE_SIZE ? (
            <div
              style={{
                display: 'flex',
                gap: theme.space[3],
                alignItems: 'center',
                justifyContent: 'center',
                marginTop: theme.space[3],
              }}
            >
              <ActionButton
                variant="secondary"
                size="sm"
                label="← Previous"
                onClick={() => setPage((p) => Math.max(0, p - 1))}
                disabled={page === 0}
              />
              <span style={{ fontSize: 13, color: theme.colors.muted }}>
                Page <strong style={{ color: theme.colors.ink }}>{page + 1}</strong> of {totalPages}
              </span>
              <ActionButton
                variant="secondary"
                size="sm"
                label="Next →"
                onClick={() => setPage((p) => Math.min(totalPages - 1, p + 1))}
                disabled={page >= totalPages - 1}
              />
            </div>
          ) : null}
        </section>
      </div>
    </div>
  )
}

export default MarketplacePage
