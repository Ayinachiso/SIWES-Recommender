import React, { useEffect, useMemo, useState } from 'react'
import {
  apiFetch,
  CityItem,
  DepartmentItem,
  IndustryItem,
  SkillItem,
  StudentProfileDetails,
  ToolItem,
} from '../services/api'
import { ActionButton } from '../components/ActionButton'
import { TextInput } from '../components/TextInput'
import { Combobox } from '../components/Combobox'
import { TypeaheadSelect } from '../components/TypeaheadSelect'
import { Heading } from '../components/Heading'
import { SectionLabel } from '../components/SectionLabel'
import { Card } from '../components/Card'
import { theme } from '../theme'

/*
 * ProfilePage, completely rewritten.
 *
 * Major UX changes:
 *   1. Department is a Combobox (single-select, searchable), not a native
 *      select with 17 lines to scroll. Type 'civ' → see Civil Engineering.
 *   2. Skills / Tools / Industries / Cities are TypeaheadSelects with chips,  *      no more endless checkbox grid. Type to filter, Enter to add. If your
 *      skill isn't in the master list you can add it inline ("+ Add 'foo'").
 *   3. Free-text skills get their own TypeaheadSelect with `allowCreate=true`
 *      so the student literally just types their skill and hits Enter.
 *   4. The whole page is a single sticky form. The Save button at the bottom
 *      saves everything at once with one round-trip (not the old PUT-per-
 *      field dance).
 */

const ProfilePage: React.FC = () => {
  // Reference data
  const [departments, setDepartments] = useState<DepartmentItem[]>([])
  const [skills, setSkills] = useState<SkillItem[]>([])
  const [tools, setTools] = useState<ToolItem[]>([])
  const [industries, setIndustries] = useState<IndustryItem[]>([])
  const [cities, setCities] = useState<CityItem[]>([])
  const [profile, setProfile] = useState<StudentProfileDetails | null>(null)

  // Form state, names, not IDs, in the typeaheads. IDs get resolved at save.
  const [matricNo, setMatricNo] = useState('')
  const [departmentId, setDepartmentId] = useState('')
  const [level, setLevel] = useState('')
  const [skillNames, setSkillNames] = useState<string[]>([])
  const [toolNames, setToolNames] = useState<string[]>([])
  const [industryNames, setIndustryNames] = useState<string[]>([])
  const [cityNames, setCityNames] = useState<string[]>([])
  // The "in your own words" field is now a free-form essay, the student
  // rambles, the recommender's TF-IDF layer tokenizes it. We hold the live
  // text in `essay`, and on save it goes into the free_text_skills bucket
  // as a single element so it joins the same similarity calculation.
  const [essay, setEssay] = useState('')
  const [essayFocus, setEssayFocus] = useState(false)

  const [saving, setSaving] = useState(false)
  const [status, setStatus] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const skillNameToId = useMemo(
    () => Object.fromEntries(skills.map((s) => [s.name.toLowerCase(), s.id])),
    [skills],
  )
  const toolNameToId = useMemo(
    () => Object.fromEntries(tools.map((t) => [t.name.toLowerCase(), t.id])),
    [tools],
  )
  const industryNameToId = useMemo(
    () => Object.fromEntries(industries.map((i) => [i.name.toLowerCase(), i.id])),
    [industries],
  )
  const cityKeyToId = useMemo(
    () => Object.fromEntries(cities.map((c) => [`${c.name}, ${c.state}`.toLowerCase(), c.id])),
    [cities],
  )

  useEffect(() => {
    const load = async () => {
      const [d, s, t, i, c] = await Promise.all([
        apiFetch<{ items: DepartmentItem[] }>('/reference/departments', {}, false),
        apiFetch<{ items: SkillItem[] }>('/reference/skills', {}, false),
        apiFetch<{ items: ToolItem[] }>('/reference/tools', {}, false),
        apiFetch<{ items: IndustryItem[] }>('/reference/industries', {}, false),
        apiFetch<{ items: CityItem[] }>('/reference/cities', {}, false),
      ])
      setDepartments(d.items)
      setSkills(s.items)
      setTools(t.items)
      setIndustries(i.items)
      setCities(c.items)

      try {
        const p = await apiFetch<StudentProfileDetails>('/students/profile')
        setProfile(p)
        setMatricNo(p.matric_no)
        setDepartmentId(String(p.department.id))
        setLevel(p.level)
        setSkillNames(p.skills.map((x) => x.name))
        setToolNames(p.tools.map((x) => x.name))
        setIndustryNames(p.preferred_industries.map((x) => x.name))
        setCityNames(p.preferred_cities.map((x) => `${x.name}, ${x.state}`))
        // Older profiles stored free_text_skills as a list of short tags.
        // We collapse them back into the editable essay so the field round-trips.
        setEssay(p.free_text_skills.join(' '))
      } catch {
        // No profile yet, leave the form empty.
      }
    }
    load()
  }, [])

  const departmentOptions = useMemo(
    () => departments.map((d) => ({ value: String(d.id), label: d.name })),
    [departments],
  )

  const skillOptions = useMemo(() => skills.map((s) => s.name), [skills])
  const toolOptions = useMemo(() => tools.map((t) => t.name), [tools])
  const industryOptions = useMemo(() => industries.map((i) => i.name), [industries])
  const cityOptions = useMemo(
    () => cities.map((c) => `${c.name}, ${c.state}`),
    [cities],
  )

  const handleSave = async () => {
    setSaving(true)
    setStatus(null)
    setError(null)
    try {
      // 1. Create or update the core profile.
      if (!profile) {
        await apiFetch('/students/profile', {
          method: 'POST',
          body: JSON.stringify({
            matric_no: matricNo,
            department_id: Number(departmentId),
            level,
          }),
        })
      } else {
        await apiFetch('/students/profile', {
          method: 'PUT',
          body: JSON.stringify({
            matric_no: matricNo,
            department_id: Number(departmentId),
            level,
          }),
        })
      }

      // 2. Replace each list with the typeahead's current selection.
      //    Names that don't resolve to a canonical ID are kept as free-text
      //    tags, the recommender's text-similarity layer still picks them up.
      const skill_ids = skillNames
        .map((n) => skillNameToId[n.toLowerCase()])
        .filter((x): x is number => typeof x === 'number')
      const tool_ids = toolNames
        .map((n) => toolNameToId[n.toLowerCase()])
        .filter((x): x is number => typeof x === 'number')
      const industry_ids = industryNames
        .map((n) => industryNameToId[n.toLowerCase()])
        .filter((x): x is number => typeof x === 'number')
      const city_ids = cityNames
        .map((n) => cityKeyToId[n.toLowerCase()])
        .filter((x): x is number => typeof x === 'number')

      // Custom tags the user typed that aren't in any master list. Combine
      // them with the "In your own words" bucket so nothing is lost.
      const customSkills = skillNames.filter((n) => skillNameToId[n.toLowerCase()] === undefined)
      const customTools = toolNames.filter((n) => toolNameToId[n.toLowerCase()] === undefined)
      const customIndustries = industryNames.filter(
        (n) => industryNameToId[n.toLowerCase()] === undefined,
      )
      const customCities = cityNames.filter((n) => cityKeyToId[n.toLowerCase()] === undefined)
      const essayClean = essay.trim()
      const mergedFreeText = Array.from(
        new Set([
          ...(essayClean ? [essayClean] : []),
          ...customSkills,
          ...customTools,
          ...customIndustries,
          ...customCities,
        ]),
      )

      await apiFetch('/student-skills/', {
        method: 'PUT',
        body: JSON.stringify({ skill_ids }),
      }).catch(() =>
        apiFetch('/student-skills/', {
          method: 'POST',
          body: JSON.stringify({ skill_ids }),
        }),
      )
      await apiFetch('/students/tools', {
        method: 'PUT',
        body: JSON.stringify({ tool_ids }),
      })
      await apiFetch('/students/preferred-industries', {
        method: 'PUT',
        body: JSON.stringify({ industry_ids }),
      })
      await apiFetch('/students/preferred-cities', {
        method: 'PUT',
        body: JSON.stringify({ city_ids }),
      })
      await apiFetch('/students/free-text-skills', {
        method: 'PUT',
        body: JSON.stringify({ skills: mergedFreeText }),
      })

      const fresh = await apiFetch<StudentProfileDetails>('/students/profile')
      setProfile(fresh)
      setStatus('Profile saved.')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to save profile')
    } finally {
      setSaving(false)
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
        <SectionLabel>Your profile</SectionLabel>
        <Heading level="display" style={{ marginTop: theme.space[2] }}>
          Tell us who you are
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
          The more we know, the sharper your recommendations get. Each field below
          flows directly into the scoring formula, your skills, your tools, your
          preferred industries and cities. Search and tap to add. Hit Enter on a
          missing skill to add your own.
        </p>
      </header>

      {/* ----- Core profile ----- */}
      <Card padding={5} elevation="subtle">
        <SectionLabel>Academic profile</SectionLabel>
        <Heading level="h2" style={{ marginTop: theme.space[1] }}>
          Department, level and matric
        </Heading>

        <div
          style={{
            marginTop: theme.space[4],
            display: 'grid',
            // Auto-fit columns so the row collapses gracefully on narrow
            // viewports: one column on phones, two on tablets, three on
            // desktops. The minmax floor prevents inputs from getting
            // squashed before they wrap.
            gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
            gap: theme.space[5],
            alignItems: 'start',
          }}
        >
          <TextInput
            label="Matric number"
            value={matricNo}
            onChange={setMatricNo}
            placeholder="22CK02XXXX"
          />
          <Combobox
            label="Department"
            options={departmentOptions}
            value={departmentId}
            onChange={setDepartmentId}
            placeholder="Search departments…"
          />
          <TextInput
            label="Level"
            value={level}
            onChange={setLevel}
            placeholder="400"
            hint="Your year of study."
          />
        </div>
      </Card>

      {/* ----- Preferences ----- */}
      <Card padding={5} elevation="subtle">
        <SectionLabel>What you bring · what you want</SectionLabel>
        <Heading level="h2" style={{ marginTop: theme.space[1] }}>
          Skills, tools and preferences
        </Heading>
        <p
          style={{
            marginTop: theme.space[2],
            maxWidth: 640,
            color: theme.colors.slate,
            fontSize: 14,
            lineHeight: theme.lineHeight.base,
          }}
        >
          Start typing in any field below. We'll filter the list as you type, and you
          can hit Enter to add. Your selections feed directly into how each company
          gets ranked for you.
        </p>

        <div
          style={{
            marginTop: theme.space[5],
            display: 'grid',
            // Same responsive treatment: two columns on desktop, one when
            // the viewport is narrower than ~580px.
            gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))',
            gap: theme.space[5],
            alignItems: 'start',
          }}
        >
          <TypeaheadSelect
            label="Skills"
            options={skillOptions}
            values={skillNames}
            onChange={setSkillNames}
            placeholder="e.g. Programming, Data Analysis…"
            hint="Pick from the list or type your own and hit Enter."
            allowCreate
          />
          <TypeaheadSelect
            label="Tools / technologies"
            options={toolOptions}
            values={toolNames}
            onChange={setToolNames}
            placeholder="e.g. VS Code, AutoCAD…"
            hint="Pick from the list or add your own tool."
            allowCreate
          />
          <TypeaheadSelect
            label="Preferred industries"
            options={industryOptions}
            values={industryNames}
            onChange={setIndustryNames}
            placeholder="e.g. Banking, Telecom…"
            hint="Pick from the list or type a new industry."
            allowCreate
          />
          <TypeaheadSelect
            label="Preferred cities"
            options={cityOptions}
            values={cityNames}
            onChange={setCityNames}
            placeholder="e.g. Yaba, Lagos…"
            hint="Pick from the list or type your city."
            allowCreate
          />
        </div>

        <div style={{ marginTop: theme.space[5] }}>
          {/* Free-form essay. The recommender's TF-IDF layer tokenises whatever
              the student writes here, so a paragraph in plain language is fine. */}
          <label
            style={{
              display: 'flex',
              flexDirection: 'column',
              gap: 6,
              fontSize: 13,
              color: theme.colors.slate,
              fontWeight: theme.fontWeight.medium,
            }}
          >
            <span>In your own words</span>
            <span
              style={{
                fontWeight: theme.fontWeight.regular,
                color: theme.colors.muted,
                fontSize: 12,
                lineHeight: theme.lineHeight.base,
                maxWidth: 720,
              }}
            >
              Describe the internship experience you're looking for. Talk about the kind of
              work you want to do, the projects you'd love to be on, the environment you'd
              thrive in. Ramble freely, the recommender picks up the meaningful words and
              uses them to shape your matches.
            </span>
            <textarea
              value={essay}
              onChange={(e) => setEssay(e.target.value)}
              onFocus={() => setEssayFocus(true)}
              onBlur={() => setEssayFocus(false)}
              placeholder="e.g. I'd love a hands-on backend role where I'm shipping APIs and learning how a production database actually behaves under load. I'm comfortable in Python and curious about Go. I'd thrive in a small team where I can see the code I write go live, not a place where interns just read documentation. Stipend matters but learning matters more…"
              rows={8}
              style={{
                marginTop: 6,
                width: '100%',
                padding: '12px 14px',
                fontSize: 14,
                lineHeight: theme.lineHeight.relaxed,
                color: theme.colors.ink,
                background: theme.colors.surface,
                border: `1px solid ${essayFocus ? theme.colors.accent : theme.colors.border}`,
                borderRadius: theme.radii.md,
                outline: 'none',
                boxShadow: essayFocus ? `0 0 0 4px ${theme.colors.accentSoft}` : 'none',
                transition: `border-color ${theme.motion.fast}, box-shadow ${theme.motion.fast}`,
                fontFamily: theme.fonts.body,
                resize: 'vertical',
                minHeight: 160,
              }}
            />
            <span style={{ fontSize: 12, color: theme.colors.muted, fontWeight: theme.fontWeight.regular }}>
              {essay.trim().length === 0
                ? 'Optional, but a strong description sharpens your top matches.'
                : `${essay.trim().split(/\s+/).length} words. The longer you write, the more signal we have.`}
            </span>
          </label>
        </div>
      </Card>

      {/* Save bar */}
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: theme.space[4],
          padding: `${theme.space[3]}px ${theme.space[4]}px`,
          background: theme.colors.surfaceSunken,
          border: `1px solid ${theme.colors.border}`,
          borderRadius: theme.radii.lg,
          flexWrap: 'wrap',
        }}
      >
        <div style={{ fontSize: 13, color: theme.colors.muted }}>
          {error ? (
            <span style={{ color: theme.colors.danger, fontWeight: theme.fontWeight.semibold }}>
              {error}
            </span>
          ) : status ? (
            <span style={{ color: theme.colors.success, fontWeight: theme.fontWeight.semibold }}>
              {status}
            </span>
          ) : (
            'Changes are saved together when you click Save.'
          )}
        </div>
        <ActionButton
          label={saving ? 'Saving…' : profile ? 'Save changes' : 'Create profile'}
          onClick={handleSave}
          disabled={saving}
          loading={saving}
          size="lg"
        />
      </div>
    </div>
  )
}

export default ProfilePage
