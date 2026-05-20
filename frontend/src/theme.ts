// =============================================================================
// theme.ts, SIWES Recommender design system.
// =============================================================================
//
// The palette is built around a warm cream surface, a deep ink for text, and
// a single terracotta accent for action. Terracotta is rare in product UI
// (most apps reach for blue) and gives the system a recognisable voice while
// still feeling restrained.
//
// Every page in the app composes against these tokens, no inline hex values
// live anywhere else in the codebase. If you need a new colour stop or
// elevation, add it here first.
// =============================================================================

export const theme = {
  colors: {
    // Foundational surfaces. Notice canvas is intentionally NOT pure white,     // a slight warmth (#fbf8f1) reads kinder under projector light and
    // photographs better in defence-day screenshots.
    canvas:         '#fbf8f1',
    canvasMuted:    '#f3eee0',
    surface:        '#ffffff',
    surfaceSunken:  '#f7f3e9',

    // Type. Three steps of contrast against the canvas.
    ink:            '#15192a',
    slate:          '#3f4659',
    muted:          '#7e8493',
    mutedSoft:      '#b9bcc6',

    // Borders. Two steps, most cards use `border`; `borderStrong` only when
    // we genuinely want emphasis (e.g. the "in production" model card).
    border:         '#ebe4d3',
    borderStrong:   '#cdc4ad',

    // The brand. One accent, two states.
    accent:         '#b25b2f',   // terracotta, primary CTA
    accentDark:     '#8a4220',   // hover / pressed
    accentSoft:     '#f5e6da',   // tinted backgrounds, focus rings

    // Functional. Used for paid/unpaid pills, success messages, warnings, errors.
    success:        '#1f6b46',
    successSoft:    '#e3f0e9',
    warning:        '#946614',
    warningSoft:    '#fbeed4',
    danger:         '#9b2727',
    dangerSoft:     '#fbe2dd',

    // Aliases kept so existing component code doesn't churn.
    panel:          '#ffffff',
  },

  fonts: {
    // Headings get a serif so the system feels editorial rather than dashboard-y.
    // Body stays clean geometric sans. The two stacks include system fallbacks
    // so the app still looks reasonable if Google Fonts fails to load.
    heading: '"Playfair Display", "Iowan Old Style", Georgia, serif',
    body:    '"Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, sans-serif',
    mono:    '"IBM Plex Mono", ui-monospace, "Courier New", monospace',
  },

  // Type scale (px). Designed for a 4/6 vertical rhythm with the lineHeights
  // below. Use the named keys, not raw numbers, when composing components.
  fontSize: {
    xs:  12,
    sm:  14,
    base: 16,
    lg:  20,
    xl:  28,
    '2xl': 40,
    '3xl': 56,
  },
  lineHeight: {
    tight: 1.15,
    base:  1.45,
    relaxed: 1.6,
  },
  fontWeight: {
    regular: 400,
    medium:  500,
    semibold: 600,
    bold:    700,
  },
  letterSpacing: {
    tight:   '-0.01em',
    normal:  '0',
    label:   '0.08em',  // tracked-out uppercase labels
  },

  // 8-pixel spacing grid. Composing in `theme.space.x` instead of raw px values
  // is what keeps the whole system in vertical rhythm.
  space: {
    1:  4,
    2:  8,
    3:  12,
    4:  16,
    5:  24,
    6:  32,
    7:  48,
    8:  64,
    9:  96,
  },

  radii: {
    sm:  6,
    md:  10,
    lg:  16,
    xl:  22,
    full: 999,
  },

  // Three deliberate elevations. Anything deeper than `floating` is wrong;
  // it means a modal needs work, not a heavier shadow.
  shadow: {
    none:     'none',
    subtle:   '0 1px 2px rgba(20, 15, 5, 0.04), 0 1px 1px rgba(20, 15, 5, 0.02)',
    raised:   '0 4px 14px rgba(20, 15, 5, 0.06), 0 2px 4px rgba(20, 15, 5, 0.04)',
    floating: '0 18px 48px rgba(20, 15, 5, 0.10), 0 8px 16px rgba(20, 15, 5, 0.06)',

    // Aliases kept so existing component code doesn't churn.
    soft:     '0 4px 14px rgba(20, 15, 5, 0.06), 0 2px 4px rgba(20, 15, 5, 0.04)',
    lift:     '0 18px 48px rgba(20, 15, 5, 0.10), 0 8px 16px rgba(20, 15, 5, 0.06)',
  },

  // Motion. One curve, three durations. Anything bouncier than this looks
  // unprofessional in a thesis-grade product.
  motion: {
    fast:   '120ms cubic-bezier(0.4, 0, 0.2, 1)',
    base:   '180ms cubic-bezier(0.4, 0, 0.2, 1)',
    slow:   '280ms cubic-bezier(0.4, 0, 0.2, 1)',
  },

  // Z-index scale. Named so nothing in the app accidentally uses z-index: 9999.
  z: {
    base:    1,
    sticky:  10,
    overlay: 50,
    popover: 100,
    modal:   200,
    toast:   300,
  },
} as const

export type Theme = typeof theme
