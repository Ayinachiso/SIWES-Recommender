import React, { useEffect } from 'react'
import { Navigate, Route, Routes, NavLink, useLocation } from 'react-router-dom'
import { theme } from './theme'
import { useAuth } from './state/AuthContext'
import LoginPage from './pages/LoginPage'
import RegisterPage from './pages/RegisterPage'
import DashboardPage from './pages/DashboardPage'
import ProfilePage from './pages/ProfilePage'
import RecommendationsPage from './pages/RecommendationsPage'
import MarketplacePage from './pages/MarketplacePage'
import BookmarksPage from './pages/BookmarksPage'
import HistoryPage from './pages/HistoryPage'
import AdminCompaniesPage from './pages/AdminCompaniesPage'
import AdminMLPage from './pages/AdminMLPage'
import AdminTaxonomyPage from './pages/AdminTaxonomyPage'

/*
 * App, the shell. Top bar with the brand mark, primary nav, and a sign-out
 * link. The body lays the page content out at a generous max-width with
 * comfortable side padding so nothing feels cramped on wide displays.
 *
 * The header uses a serif logotype + a tiny terracotta dot. The "Covenant
 * University" descriptor sits underneath in muted small caps. That little
 * vertical stack is enough to make the header read as a designed product
 * rather than a default dashboard.
 */

const App: React.FC = () => {
  const { user, token, loading, logout } = useAuth()
  const location = useLocation()

  useEffect(() => {
    // Inject (or refresh) the global stylesheet. If the tag already exists
    // we overwrite its content so HMR picks up edits without a hard reload.
    let tag = document.getElementById('siwes-print-styles') as HTMLStyleElement | null
    if (!tag) {
      tag = document.createElement('style')
      tag.id = 'siwes-print-styles'
      document.head.appendChild(tag)
    }
    tag.textContent = `
      /* Global reset, every element sizes width/height with padding +
         border included. Without this, inputs with width:100% and
         padding overflow their grid columns. */
      *, *::before, *::after { box-sizing: border-box; }

      /* Inputs / textareas inherit body font. Some browsers (Safari)
         default them to system fonts otherwise. */
      input, textarea, select, button { font-family: inherit; }

      @media print {
        body { background: #fff !important; }
        header, aside, nav, button { display: none !important; }
        section, article { box-shadow: none !important; page-break-inside: avoid; }
        a[href^="http"]::after { content: " (" attr(href) ")"; font-size: 0.85em; }
      }
    `
  }, [])

  if (loading) {
    return (
      <div
        style={{
          padding: 40,
          fontFamily: theme.fonts.body,
          color: theme.colors.muted,
        }}
      >
        Loading SIWES Recommender…
      </div>
    )
  }

  const isAuthPage = location.pathname === '/login' || location.pathname === '/register'

  if (!token && !isAuthPage) {
    return <Navigate to="/login" replace />
  }
  if (token && isAuthPage) {
    return <Navigate to="/dashboard" replace />
  }

  const linkStyle = ({ isActive }: { isActive: boolean }): React.CSSProperties => ({
    textDecoration: 'none',
    color: isActive ? theme.colors.ink : theme.colors.slate,
    fontWeight: isActive ? theme.fontWeight.semibold : theme.fontWeight.medium,
    fontSize: 14,
    padding: '6px 0',
    position: 'relative',
    transition: `color ${theme.motion.fast}`,
    // The active state gets an accent underline, drawn as a pseudo via box-shadow.
    boxShadow: isActive ? `inset 0 -2px 0 ${theme.colors.accent}` : 'none',
  })

  return (
    <div
      style={{
        minHeight: '100vh',
        background: theme.colors.canvas,
        fontFamily: theme.fonts.body,
        color: theme.colors.ink,
      }}
    >
      {token ? (
        <header
          style={{
            background: theme.colors.surface,
            borderBottom: `1px solid ${theme.colors.border}`,
            position: 'sticky',
            top: 0,
            zIndex: theme.z.sticky,
            backdropFilter: 'saturate(180%) blur(4px)',
          }}
        >
          <div
            style={{
              maxWidth: 1240,
              margin: '0 auto',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              padding: `${theme.space[3]}px ${theme.space[5]}px`,
              gap: theme.space[5],
            }}
          >
            <NavLink to="/dashboard" style={{ textDecoration: 'none' }}>
              <div style={{ display: 'flex', alignItems: 'baseline', gap: 8 }}>
                <span
                  aria-hidden
                  style={{
                    width: 8,
                    height: 8,
                    borderRadius: '50%',
                    background: theme.colors.accent,
                    boxShadow: `0 0 0 4px ${theme.colors.accentSoft}`,
                    display: 'inline-block',
                    transform: 'translateY(2px)',
                  }}
                />
                <h1
                  style={{
                    margin: 0,
                    fontFamily: theme.fonts.heading,
                    color: theme.colors.ink,
                    fontSize: 22,
                    fontWeight: theme.fontWeight.bold,
                    letterSpacing: theme.letterSpacing.tight,
                  }}
                >
                  SIWES Recommender
                </h1>
                <span
                  style={{
                    fontSize: 10,
                    letterSpacing: theme.letterSpacing.label,
                    textTransform: 'uppercase',
                    color: theme.colors.muted,
                    marginLeft: 4,
                  }}
                >
                  Covenant University
                </span>
              </div>
            </NavLink>

            <nav
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: theme.space[5],
                flexWrap: 'wrap',
              }}
            >
              <NavLink to="/dashboard" style={linkStyle}>Home</NavLink>
              <NavLink to="/profile" style={linkStyle}>Profile</NavLink>
              <NavLink to="/recommendations" style={linkStyle}>Recommendations</NavLink>
              <NavLink to="/marketplace" style={linkStyle}>Marketplace</NavLink>
              <NavLink to="/bookmarks" style={linkStyle}>Bookmarks</NavLink>
              <NavLink to="/history" style={linkStyle}>History</NavLink>
              {user?.role === 'admin' ? (
                <>
                  <NavLink to="/admin/companies" style={linkStyle}>Companies</NavLink>
                  <NavLink to="/admin/taxonomy" style={linkStyle}>Taxonomy</NavLink>
                  <NavLink to="/admin/ml" style={linkStyle}>Model</NavLink>
                </>
              ) : null}
            </nav>

            <button
              type="button"
              onClick={logout}
              style={{
                border: `1px solid ${theme.colors.border}`,
                borderRadius: theme.radii.full,
                padding: '7px 16px',
                background: 'transparent',
                cursor: 'pointer',
                color: theme.colors.slate,
                fontSize: 13,
                fontWeight: theme.fontWeight.semibold,
                transition: `background ${theme.motion.fast}, color ${theme.motion.fast}`,
              }}
              onMouseEnter={(e) => {
                e.currentTarget.style.background = theme.colors.surfaceSunken
                e.currentTarget.style.color = theme.colors.ink
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.background = 'transparent'
                e.currentTarget.style.color = theme.colors.slate
              }}
            >
              Sign out
            </button>
          </div>
        </header>
      ) : null}

      <main style={{ padding: token ? `${theme.space[6]}px ${theme.space[5]}px` : '0' }}>
        <div
          style={{
            maxWidth: 1240,
            margin: '0 auto',
          }}
        >
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/dashboard" element={<DashboardPage />} />
            <Route path="/profile" element={<ProfilePage />} />
            <Route path="/recommendations" element={<RecommendationsPage />} />
            <Route path="/marketplace" element={<MarketplacePage />} />
            <Route path="/bookmarks" element={<BookmarksPage />} />
            <Route path="/history" element={<HistoryPage />} />
            <Route path="/admin/companies" element={<AdminCompaniesPage />} />
            <Route path="/admin/taxonomy" element={<AdminTaxonomyPage />} />
            <Route path="/admin/ml" element={<AdminMLPage />} />
            <Route path="*" element={<Navigate to={token ? '/dashboard' : '/login'} replace />} />
          </Routes>
        </div>
      </main>
    </div>
  )
}

export default App
