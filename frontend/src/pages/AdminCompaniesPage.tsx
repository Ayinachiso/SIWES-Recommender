// This is the page admins use to manage companies. They can add a
// new company by filling in the form at the top (name, industry,
// city, what kind of company it is, the website, whether they pay
// interns) and the list below shows every company that's already
// in the system.
import React, { useEffect, useState } from 'react'
import {
  apiFetch,
  CityItem,
  CompanyAdminItem,
  CompanyListResponse,
  IndustryItem,
} from '../services/api'
import { ActionButton } from '../components/ActionButton'
import { Card } from '../components/Card'
import { Chip } from '../components/Chip'
import { Combobox } from '../components/Combobox'
import { Heading } from '../components/Heading'
import { SectionLabel } from '../components/SectionLabel'
import { TextInput } from '../components/TextInput'
import { theme } from '../theme'

const AdminCompaniesPage: React.FC = () => {
  const [companies, setCompanies] = useState<CompanyAdminItem[]>([])
  const [industries, setIndustries] = useState<IndustryItem[]>([])
  const [cities, setCities] = useState<CityItem[]>([])
  const [name, setName] = useState('')
  const [industryId, setIndustryId] = useState('')
  const [cityId, setCityId] = useState('')
  const [companyType, setCompanyType] = useState('')
  const [websiteUrl, setWebsiteUrl] = useState('')
  const [paysStipend, setPaysStipend] = useState(false)
  const [stipendAmount, setStipendAmount] = useState('')
  const [status, setStatus] = useState<string | null>(null)

  const load = async () => {
    const [c, i, ct] = await Promise.all([
      apiFetch<CompanyListResponse>('/admin/companies/'),
      apiFetch<{ items: IndustryItem[] }>('/reference/industries', {}, false),
      apiFetch<{ items: CityItem[] }>('/reference/cities', {}, false),
    ])
    setCompanies(c.items)
    setIndustries(i.items)
    setCities(ct.items)
  }
  useEffect(() => { load() }, [])

  const handleCreate = async () => {
    setStatus(null)
    try {
      const stipendNumber = paysStipend && stipendAmount.trim() ? Number(stipendAmount.trim()) : null
      // Normalize the URL: trim, then add a protocol if the admin typed a
      // bare hostname like "andela.com". Avoids the form quietly silently
      // storing an unclickable link.
      const rawUrl = websiteUrl.trim()
      const normalizedUrl = rawUrl
        ? /^https?:\/\//i.test(rawUrl)
          ? rawUrl
          : `https://${rawUrl}`
        : null
      await apiFetch('/admin/companies/', {
        method: 'POST',
        body: JSON.stringify({
          name,
          industry_id: Number(industryId),
          city_id: cityId ? Number(cityId) : null,
          company_type: companyType,
          description: null,
          website_url: normalizedUrl,
          internship_roles: null,
          source: 'Admin entry',
          verified: false,
          is_active: true,
          pays_stipend: paysStipend,
          stipend_amount_naira: stipendNumber,
        }),
      })
      setName(''); setIndustryId(''); setCityId(''); setCompanyType('')
      setWebsiteUrl('')
      setPaysStipend(false); setStipendAmount('')
      await load()
      setStatus('Company created.')
    } catch (err) {
      setStatus(err instanceof Error ? err.message : 'Unable to create company')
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
        <SectionLabel>Admin · companies</SectionLabel>
        <Heading level="display" style={{ marginTop: theme.space[2] }}>
          Company directory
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
          Add and review the companies students can be matched with. Every
          entry feeds the recommender and the marketplace.
        </p>
      </header>

      <Card padding={5} elevation="subtle">
        <SectionLabel>Onboarding</SectionLabel>
        <Heading level="h2" style={{ marginTop: 4 }}>Add a company</Heading>

        <div
          style={{
            marginTop: theme.space[4],
            display: 'grid',
            // Fixed two-column layout, locked to the card. `minmax(0, 1fr)`
            // is the canonical way to make grid columns share width
            // evenly without overflowing the container, the `0` floor
            // lets the columns shrink past their content's intrinsic
            // size so long URLs / long industry names can't push the
            // right column out of the card.
            gridTemplateColumns: 'repeat(2, minmax(0, 1fr))',
            // Bigger column gap than row gap so each pair has clear
            // breathing room between them.
            rowGap: theme.space[4],
            columnGap: theme.space[6],
            alignItems: 'start',
          }}
        >
          <TextInput label="Company name" value={name} onChange={setName} placeholder="e.g. Andela" />
          <Combobox
            label="Industry"
            options={[{ value: '', label: 'Select industry' }, ...industries.map((i) => ({ value: String(i.id), label: i.name }))]}
            value={industryId}
            onChange={setIndustryId}
            placeholder="Search industries…"
          />
          <Combobox
            label="City"
            options={[{ value: '', label: 'Select city' }, ...cities.map((c) => ({ value: String(c.id), label: `${c.name}, ${c.state}` }))]}
            value={cityId}
            onChange={setCityId}
            placeholder="Search cities…"
          />
          <TextInput
            label="Company type"
            value={companyType}
            onChange={setCompanyType}
            placeholder="e.g. Startup, Bank, Manufacturer"
          />
          <TextInput
            label="Website URL"
            value={websiteUrl}
            onChange={setWebsiteUrl}
            placeholder="e.g. https://andela.com"
            hint="Optional. We'll add https:// if you omit it."
          />
          <label
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: 8,
              fontSize: 13,
              fontWeight: theme.fontWeight.medium,
              color: theme.colors.slate,
              // Align with the input baselines on the same row.
              paddingTop: 22,
            }}
          >
            <input
              type="checkbox"
              checked={paysStipend}
              onChange={() => setPaysStipend((p) => !p)}
              style={{ accentColor: theme.colors.accent, width: 16, height: 16 }}
            />
            Company pays interns a stipend
          </label>
          {paysStipend ? (
            <>
              <TextInput
                label="Stipend (₦/month)"
                value={stipendAmount}
                onChange={setStipendAmount}
                placeholder="e.g. 50000"
                hint="Optional. Best-effort monthly amount."
              />
              {/* Filler keeps the next row tidy when stipend amount appears. */}
              <div />
            </>
          ) : null}
        </div>

        <div style={{ marginTop: theme.space[5], display: 'flex', gap: theme.space[3], alignItems: 'center', flexWrap: 'wrap' }}>
          <ActionButton label="Create company" onClick={handleCreate} disabled={!name.trim() || !industryId} />
          {status ? (
            <span style={{ fontSize: 13, color: theme.colors.accent, fontWeight: theme.fontWeight.semibold }}>
              {status}
            </span>
          ) : null}
        </div>
      </Card>

      <Card padding={5} elevation="subtle">
        <SectionLabel>Directory</SectionLabel>
        <Heading level="h2" style={{ marginTop: 4 }}>
          Registered companies ({companies.length})
        </Heading>

        <div style={{ marginTop: theme.space[4], display: 'grid', gap: theme.space[2] }}>
          {companies.map((c) => (
            <div
              key={c.id}
              style={{
                display: 'grid',
                gridTemplateColumns: 'minmax(0, 1fr) auto',
                gap: theme.space[3],
                alignItems: 'center',
                padding: '12px 14px',
                background: theme.colors.surfaceSunken,
                border: `1px solid ${theme.colors.border}`,
                borderRadius: theme.radii.md,
              }}
            >
              <div style={{ minWidth: 0 }}>
                <div style={{ fontWeight: theme.fontWeight.semibold, color: theme.colors.ink, fontSize: 14 }}>
                  {c.name}
                </div>
                <div style={{ fontSize: 12, color: theme.colors.muted, marginTop: 2 }}>
                  {c.industry_name} · {c.company_type}
                </div>
                {c.website_url ? (
                  <a
                    href={c.website_url}
                    target="_blank"
                    rel="noreferrer"
                    style={{
                      display: 'inline-block',
                      marginTop: 4,
                      fontSize: 12,
                      color: theme.colors.accent,
                      textDecoration: 'none',
                      fontWeight: theme.fontWeight.medium,
                      wordBreak: 'break-all',
                    }}
                  >
                    {c.website_url.replace(/^https?:\/\//, '')} ↗
                  </a>
                ) : null}
              </div>
              <div style={{ display: 'flex', gap: 6, alignItems: 'center', flexWrap: 'wrap' }}>
                {c.verified ? <Chip variant="warning" size="sm">Verified</Chip> : null}
                {c.pays_stipend ? (
                  <Chip variant="success" size="sm">
                    {c.stipend_amount_naira ? `₦${c.stipend_amount_naira.toLocaleString()}/mo` : 'Paid'}
                  </Chip>
                ) : (
                  <Chip variant="neutral" size="sm">Unpaid</Chip>
                )}
              </div>
            </div>
          ))}
        </div>
      </Card>
    </div>
  )
}

export default AdminCompaniesPage
