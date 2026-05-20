// This is the page admins use to manage the big lists that the rest
// of the app picks from: the list of industries, the list of skills,
// and the list of tools. The admin picks which list they want to
// edit, types a new entry, and hits Add. Useful when a student types
// their own custom skill and you want to make it official.
import React, { useEffect, useState } from 'react'
import { apiFetch, TaxonomyListResponse } from '../services/api'
import { ActionButton } from '../components/ActionButton'
import { Card } from '../components/Card'
import { Chip } from '../components/Chip'
import { Combobox } from '../components/Combobox'
import { Heading } from '../components/Heading'
import { SectionLabel } from '../components/SectionLabel'
import { TextInput } from '../components/TextInput'
import { theme } from '../theme'

const AdminTaxonomyPage: React.FC = () => {
  const [resource, setResource] = useState<'industries' | 'skills' | 'tools'>('industries')
  const [items, setItems] = useState<TaxonomyListResponse | null>(null)
  const [name, setName] = useState('')
  const [status, setStatus] = useState<string | null>(null)

  const load = async () => {
    const data = await apiFetch<TaxonomyListResponse>(`/admin/taxonomy/${resource}`)
    setItems(data)
  }
  useEffect(() => { load() }, [resource])

  const handleCreate = async () => {
    setStatus(null)
    try {
      await apiFetch(`/admin/taxonomy/${resource}`, {
        method: 'POST',
        body: JSON.stringify({ name }),
      })
      setName('')
      await load()
      setStatus('Created.')
    } catch (err) {
      setStatus(err instanceof Error ? err.message : 'Unable to create')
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
        <SectionLabel>Admin · taxonomy</SectionLabel>
        <Heading level="display" style={{ marginTop: theme.space[2] }}>
          Reference taxonomy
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
          Manage the master lists of industries, skills and tools that companies and
          students draw from. Adding a new entry takes effect immediately across the app.
        </p>
      </header>

      <Card padding={5} elevation="subtle">
        <SectionLabel>Add a new entry</SectionLabel>
        <Heading level="h2" style={{ marginTop: 4 }}>Create</Heading>
        <div
          style={{
            marginTop: theme.space[4],
            display: 'grid',
            gridTemplateColumns: '200px minmax(0, 1fr) auto',
            gap: theme.space[3],
            alignItems: 'end',
          }}
        >
          <Combobox
            label="Resource"
            options={[
              { value: 'industries', label: 'Industries' },
              { value: 'skills', label: 'Skills' },
              { value: 'tools', label: 'Tools' },
            ]}
            value={resource}
            onChange={(v) => setResource(v as typeof resource)}
          />
          <TextInput label="Name" value={name} onChange={setName} placeholder="e.g. Aerospace" />
          <ActionButton label="Add" onClick={handleCreate} disabled={!name.trim()} />
        </div>
        {status ? (
          <p style={{ marginTop: theme.space[3], fontSize: 13, color: theme.colors.accent, fontWeight: theme.fontWeight.semibold }}>
            {status}
          </p>
        ) : null}
      </Card>

      <Card padding={5} elevation="subtle">
        <SectionLabel>Current entries</SectionLabel>
        <Heading level="h2" style={{ marginTop: 4 }}>
          {resource[0].toUpperCase() + resource.slice(1)} ({items?.total ?? 0})
        </Heading>
        <div
          style={{
            marginTop: theme.space[4],
            display: 'flex',
            flexWrap: 'wrap',
            gap: theme.space[2],
          }}
        >
          {items?.items.map((entry) => (
            <Chip key={entry.id} variant="neutral" size="sm">
              {entry.name}
            </Chip>
          ))}
        </div>
      </Card>
    </div>
  )
}

export default AdminTaxonomyPage
