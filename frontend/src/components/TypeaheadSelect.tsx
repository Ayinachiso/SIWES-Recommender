import React from 'react'
import { theme } from '../theme'
import { Chip } from './Chip'

// This is the picker that lets the user choose multiple things from
// a list, like the skills tags on LinkedIn. You start typing, the
// list filters down to matches, you hit Enter to add the one you
// want, and it shows up as a chip above the input. Click the small
// × on a chip to remove it. If we set `allowCreate` to true and the
// user types something that isn't on the list, we offer to add it
// as a brand new tag (we also clean up the casing, so PROJECT
// MANAGMENT becomes Project Managment). Keyboard works too: arrow
// keys to move, Enter to pick, Escape to close, Backspace on an
// empty input deletes the last chip.

type TypeaheadSelectProps = {
  label?: string
  options: string[]                   // master list (e.g. all canonical skills)
  values: string[]                    // currently selected values
  onChange: (next: string[]) => void
  placeholder?: string
  allowCreate?: boolean               // show "+ Add 'foo'" path
  hint?: string
  emptyMessage?: string
}

export const TypeaheadSelect: React.FC<TypeaheadSelectProps> = ({
  label,
  options,
  values,
  onChange,
  placeholder = 'Start typing to find or add…',
  allowCreate = false,
  hint,
  emptyMessage = 'No matches.',
}) => {
  const [query, setQuery] = React.useState('')
  const [open, setOpen] = React.useState(false)
  const [highlight, setHighlight] = React.useState(0)
  const wrapperRef = React.useRef<HTMLDivElement | null>(null)
  const inputRef = React.useRef<HTMLInputElement | null>(null)

  // Filter visible options: substring match, exclude already-selected.
  const filtered = React.useMemo(() => {
    const q = query.trim().toLowerCase()
    const selected = new Set(values.map((v) => v.toLowerCase()))
    return options
      .filter((opt) => !selected.has(opt.toLowerCase()))
      .filter((opt) => (q ? opt.toLowerCase().includes(q) : true))
  }, [options, values, query])

  // Decide whether to surface the "+ Add 'foo'" row at the bottom.
  const trimmedQuery = query.trim()
  const exactMatch =
    trimmedQuery.length > 0 &&
    options.some((o) => o.toLowerCase() === trimmedQuery.toLowerCase())
  const alreadySelected = values.some((v) => v.toLowerCase() === trimmedQuery.toLowerCase())
  const showCreate =
    allowCreate && trimmedQuery.length > 0 && !exactMatch && !alreadySelected

  // The complete row list (filtered + maybe-create) used for keyboard nav.
  const totalRows = filtered.length + (showCreate ? 1 : 0)

  // Click-outside handler.
  React.useEffect(() => {
    const onDocClick = (e: MouseEvent) => {
      if (wrapperRef.current && !wrapperRef.current.contains(e.target as Node)) {
        setOpen(false)
      }
    }
    document.addEventListener('mousedown', onDocClick)
    return () => document.removeEventListener('mousedown', onDocClick)
  }, [])

  // Keep highlight in range when filter changes.
  React.useEffect(() => {
    if (highlight >= totalRows) setHighlight(Math.max(0, totalRows - 1))
  }, [totalRows, highlight])

  // Title-case a string the user typed, "PROJECT MANAGMENT" → "Project Managment".
  // We only apply this to free-text additions (the "+ Add 'foo'" path), so canonical
  // options keep whatever casing the master list uses.
  const titleCase = (s: string) =>
    s
      .trim()
      .toLowerCase()
      .split(/\s+/)
      .map((w) => (w ? w[0].toUpperCase() + w.slice(1) : w))
      .join(' ')

  const commit = (value: string, isCustom = false) => {
    const cleaned = isCustom ? titleCase(value) : value
    if (!cleaned) return
    if (values.some((v) => v.toLowerCase() === cleaned.toLowerCase())) return
    onChange([...values, cleaned])
    setQuery('')
    setHighlight(0)
    inputRef.current?.focus()
  }

  const onKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'ArrowDown') {
      e.preventDefault()
      setOpen(true)
      setHighlight((h) => Math.min(h + 1, Math.max(0, totalRows - 1)))
    } else if (e.key === 'ArrowUp') {
      e.preventDefault()
      setHighlight((h) => Math.max(0, h - 1))
    } else if (e.key === 'Enter') {
      e.preventDefault()
      if (highlight < filtered.length) {
        commit(filtered[highlight])
      } else if (showCreate) {
        commit(trimmedQuery, true)
      }
    } else if (e.key === 'Escape') {
      setOpen(false)
    } else if (e.key === 'Backspace' && query.length === 0 && values.length > 0) {
      onChange(values.slice(0, -1))
    }
  }

  return (
    <div
      ref={wrapperRef}
      style={{
        display: 'flex',
        flexDirection: 'column',
        gap: 6,
        position: 'relative',
        fontSize: 13,
        color: theme.colors.slate,
        fontWeight: theme.fontWeight.medium,
        // Lift the whole wrapper while open so the dropdown always paints
        // above any later sibling rows.
        zIndex: open ? theme.z.popover : 'auto',
      }}
    >
      {label ? <span>{label}</span> : null}

      {/* Chip cluster + input. Visually one component. */}
      <div
        onClick={() => {
          inputRef.current?.focus()
          setOpen(true)
        }}
        style={{
          display: 'flex',
          flexWrap: 'wrap',
          gap: 6,
          padding: '8px 10px',
          background: theme.colors.surface,
          border: `1px solid ${open ? theme.colors.accent : theme.colors.border}`,
          borderRadius: theme.radii.md,
          boxShadow: open ? `0 0 0 4px ${theme.colors.accentSoft}` : 'none',
          minHeight: 44,
          alignItems: 'center',
          transition: `border-color ${theme.motion.fast}, box-shadow ${theme.motion.fast}`,
          cursor: 'text',
        }}
      >
        {values.map((v) => (
          <Chip
            key={v}
            variant="accent"
            onRemove={() => onChange(values.filter((x) => x !== v))}
          >
            {v}
          </Chip>
        ))}
        <input
          ref={inputRef}
          value={query}
          onChange={(e) => {
            setQuery(e.target.value)
            setOpen(true)
            setHighlight(0)
          }}
          onFocus={() => setOpen(true)}
          onKeyDown={onKeyDown}
          placeholder={values.length === 0 ? placeholder : ''}
          style={{
            flex: '1 1 100px',
            minWidth: 100,
            background: 'transparent',
            border: 'none',
            outline: 'none',
            color: theme.colors.ink,
            fontSize: 14,
            padding: '4px 2px',
          }}
        />
      </div>

      {/* Dropdown popover. Only rendered when open AND there's something to show. */}
      {open && (filtered.length > 0 || showCreate) ? (
        <ul
          role="listbox"
          style={{
            position: 'absolute',
            top: '100%',
            left: 0,
            right: 0,
            marginTop: 6,
            background: theme.colors.surface,
            border: `1px solid ${theme.colors.border}`,
            borderRadius: theme.radii.md,
            boxShadow: theme.shadow.floating,
            listStyle: 'none',
            padding: 4,
            margin: 0,
            maxHeight: 240,
            overflowY: 'auto',
            zIndex: theme.z.popover,
          }}
        >
          {filtered.map((opt, idx) => (
            <li
              key={opt}
              onMouseEnter={() => setHighlight(idx)}
              onMouseDown={(e) => {
                e.preventDefault()
                commit(opt)
              }}
              style={{
                padding: '8px 12px',
                borderRadius: theme.radii.sm,
                cursor: 'pointer',
                fontSize: 14,
                color: theme.colors.ink,
                background:
                  highlight === idx ? theme.colors.accentSoft : 'transparent',
                fontWeight: highlight === idx ? theme.fontWeight.semibold : theme.fontWeight.regular,
              }}
            >
              {opt}
            </li>
          ))}
          {showCreate ? (
            <li
              onMouseEnter={() => setHighlight(filtered.length)}
              onMouseDown={(e) => {
                e.preventDefault()
                commit(trimmedQuery, true)
              }}
              style={{
                padding: '8px 12px',
                borderRadius: theme.radii.sm,
                cursor: 'pointer',
                fontSize: 13,
                color: theme.colors.accentDark,
                fontStyle: 'italic',
                borderTop: filtered.length ? `1px solid ${theme.colors.border}` : 'none',
                marginTop: filtered.length ? 4 : 0,
                paddingTop: filtered.length ? 10 : 8,
                background:
                  highlight === filtered.length ? theme.colors.accentSoft : 'transparent',
              }}
            >
              + Add "{titleCase(trimmedQuery)}"
            </li>
          ) : null}
        </ul>
      ) : null}

      {open && filtered.length === 0 && !showCreate && trimmedQuery.length > 0 ? (
        <div
          style={{
            position: 'absolute',
            top: '100%',
            left: 0,
            right: 0,
            marginTop: 6,
            padding: '12px 14px',
            background: theme.colors.surface,
            border: `1px solid ${theme.colors.border}`,
            borderRadius: theme.radii.md,
            boxShadow: theme.shadow.raised,
            color: theme.colors.muted,
            fontSize: 13,
            zIndex: theme.z.popover,
          }}
        >
          {emptyMessage}
        </div>
      ) : null}

      {hint ? (
        <span style={{ fontSize: 12, color: theme.colors.muted, fontWeight: theme.fontWeight.regular }}>
          {hint}
        </span>
      ) : null}
    </div>
  )
}
