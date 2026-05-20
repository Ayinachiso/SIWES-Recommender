import React from 'react'
import { theme } from '../theme'

// A Combobox is a dropdown you can also type into to filter the
// options. Same idea as the TypeaheadSelect but the user is only
// allowed to pick one thing, not a bunch. We use it for the
// Department picker on the profile page so the student doesn't
// have to scroll through every department to find theirs.

type Option = { value: string; label: string }

type ComboboxProps = {
  label?: string
  options: Option[]
  value: string
  onChange: (next: string) => void
  placeholder?: string
  hint?: string
}

export const Combobox: React.FC<ComboboxProps> = ({
  label,
  options,
  value,
  onChange,
  placeholder = 'Search…',
  hint,
}) => {
  const [open, setOpen] = React.useState(false)
  const [query, setQuery] = React.useState('')
  const [highlight, setHighlight] = React.useState(0)
  const wrapperRef = React.useRef<HTMLDivElement | null>(null)
  const inputRef = React.useRef<HTMLInputElement | null>(null)

  const selectedLabel = React.useMemo(
    () => options.find((o) => o.value === value)?.label ?? '',
    [options, value],
  )

  // While the dropdown is open we filter by the typed query. While closed we
  // show the selected option's label as the input value.
  const displayValue = open ? query : selectedLabel

  const filtered = React.useMemo(() => {
    const q = query.trim().toLowerCase()
    return q ? options.filter((o) => o.label.toLowerCase().includes(q)) : options
  }, [options, query])

  React.useEffect(() => {
    const onDocClick = (e: MouseEvent) => {
      if (wrapperRef.current && !wrapperRef.current.contains(e.target as Node)) {
        setOpen(false)
        setQuery('')
      }
    }
    document.addEventListener('mousedown', onDocClick)
    return () => document.removeEventListener('mousedown', onDocClick)
  }, [])

  const commit = (opt: Option) => {
    onChange(opt.value)
    setOpen(false)
    setQuery('')
    setHighlight(0)
  }

  const onKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'ArrowDown') {
      e.preventDefault()
      setOpen(true)
      setHighlight((h) => Math.min(h + 1, Math.max(0, filtered.length - 1)))
    } else if (e.key === 'ArrowUp') {
      e.preventDefault()
      setHighlight((h) => Math.max(0, h - 1))
    } else if (e.key === 'Enter') {
      e.preventDefault()
      if (filtered[highlight]) commit(filtered[highlight])
    } else if (e.key === 'Escape') {
      setOpen(false)
      setQuery('')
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
        // above any later sibling cards or form rows.
        zIndex: open ? theme.z.popover : 'auto',
      }}
    >
      {label ? <span>{label}</span> : null}
      <input
        ref={inputRef}
        value={displayValue}
        placeholder={placeholder}
        onFocus={() => { setOpen(true); setQuery(''); }}
        onChange={(e) => { setQuery(e.target.value); setOpen(true); setHighlight(0); }}
        onKeyDown={onKeyDown}
        style={{
          width: '100%',
          padding: '10px 14px',
          fontSize: 14,
          color: theme.colors.ink,
          background: theme.colors.surface,
          border: `1px solid ${open ? theme.colors.accent : theme.colors.border}`,
          borderRadius: theme.radii.md,
          outline: 'none',
          boxShadow: open ? `0 0 0 4px ${theme.colors.accentSoft}` : 'none',
          transition: `border-color ${theme.motion.fast}, box-shadow ${theme.motion.fast}`,
        }}
      />

      {open ? (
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
            maxHeight: 260,
            overflowY: 'auto',
            zIndex: theme.z.popover,
          }}
        >
          {filtered.length === 0 ? (
            <li style={{ padding: '10px 12px', color: theme.colors.muted, fontSize: 13 }}>
              No matches.
            </li>
          ) : (
            filtered.map((opt, idx) => (
              <li
                key={opt.value}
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
                  background: highlight === idx ? theme.colors.accentSoft : 'transparent',
                  fontWeight: opt.value === value ? theme.fontWeight.semibold : theme.fontWeight.regular,
                }}
              >
                {opt.label}
              </li>
            ))
          )}
        </ul>
      ) : null}

      {hint ? (
        <span style={{ fontSize: 12, color: theme.colors.muted, fontWeight: theme.fontWeight.regular }}>
          {hint}
        </span>
      ) : null}
    </div>
  )
}
