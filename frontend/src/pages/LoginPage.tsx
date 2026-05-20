// This is the sign-in page. The screen splits into two halves:
// on the left we show our pitch, on the right is the actual form
// where the user types their email and password. When they sign
// in successfully we save their login token and send them straight
// to the dashboard.
import React, { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { apiFetch, LoginResponse } from '../services/api'
import { ActionButton } from '../components/ActionButton'
import { TextInput } from '../components/TextInput'
import { Heading } from '../components/Heading'
import { SectionLabel } from '../components/SectionLabel'
import { theme } from '../theme'
import { useAuth } from '../state/AuthContext'

/*
 * LoginPage, two-column hero. Left side is brand-statement editorial copy
 * (gives the page presence and tells the panel "this is a thought-out
 * product"). Right side is the actual sign-in form, on a card with
 * generous padding and a clear primary CTA.
 */

const LoginPage: React.FC = () => {
  const navigate = useNavigate()
  const { login } = useAuth()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault()
    setError(null)
    setLoading(true)
    try {
      const data = await apiFetch<LoginResponse>(
        '/auth/login',
        { method: 'POST', body: JSON.stringify({ email, password }) },
        false,
      )
      await login(data.access_token)
      navigate('/dashboard')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Sign in failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div
      style={{
        minHeight: '100vh',
        display: 'grid',
        // Two columns on desktop, single column on narrow viewports. The
        // brand panel will stack above the form on phones.
        gridTemplateColumns: 'repeat(auto-fit, minmax(380px, 1fr))',
        background: theme.colors.canvas,
      }}
    >
      {/* Left, brand panel. */}
      <aside
        style={{
          background: `linear-gradient(160deg, ${theme.colors.canvas} 0%, ${theme.colors.canvasMuted} 100%)`,
          padding: `${theme.space[8]}px ${theme.space[7]}px`,
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'space-between',
          borderRight: `1px solid ${theme.colors.border}`,
        }}
      >
        <div style={{ display: 'flex', alignItems: 'baseline', gap: 8 }}>
          <span
            aria-hidden
            style={{
              width: 10,
              height: 10,
              borderRadius: '50%',
              background: theme.colors.accent,
              boxShadow: `0 0 0 5px ${theme.colors.accentSoft}`,
              display: 'inline-block',
            }}
          />
          <span
            style={{
              fontFamily: theme.fonts.heading,
              fontSize: 22,
              fontWeight: theme.fontWeight.bold,
              color: theme.colors.ink,
              letterSpacing: theme.letterSpacing.tight,
            }}
          >
            SIWES
          </span>
        </div>

        <div style={{ maxWidth: 460 }}>
          <SectionLabel>Industrial Training Placement Recommendation System</SectionLabel>
          <Heading level="display" style={{ marginTop: theme.space[3] }}>
            Find the internship that actually moves your career forward.
          </Heading>
          <p
            style={{
              marginTop: theme.space[4],
              fontSize: 16,
              lineHeight: theme.lineHeight.relaxed,
              color: theme.colors.slate,
              fontFamily: theme.fonts.body,
            }}
          >
            A research-backed recommender for Covenant University SIWES students. We match
            your department, skills and interests against real placement data from hundreds
            of Nigerian companies, and show you the exact reasoning behind every
            recommendation.
          </p>
        </div>

        <p style={{ fontSize: 12, color: theme.colors.muted }}>
          Final-year project · College of Science &amp; Technology
        </p>
      </aside>

      {/* Right, sign-in form. */}
      <section
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          padding: theme.space[6],
        }}
      >
        <div
          style={{
            width: '100%',
            maxWidth: 420,
            background: theme.colors.surface,
            borderRadius: theme.radii.xl,
            border: `1px solid ${theme.colors.border}`,
            boxShadow: theme.shadow.raised,
            padding: theme.space[6],
          }}
        >
          <SectionLabel>Welcome back</SectionLabel>
          <Heading level="h1" style={{ marginTop: 6 }}>
            Sign in
          </Heading>
          <p
            style={{
              marginTop: theme.space[2],
              color: theme.colors.muted,
              fontSize: 14,
              lineHeight: theme.lineHeight.base,
            }}
          >
            Access your dashboard and personalised placement recommendations.
            We'll keep you signed in for 30 days so you don't have to do this often.
          </p>

          {/*
            The form has method="post" and named inputs with autoComplete hints
            so Chrome / Edge / Firefox / Safari recognise this as a real login
            form and offer to save your credentials after a successful sign-in.
            Next time you visit, the password manager autofills both fields.
          */}
          <form
            onSubmit={handleSubmit}
            method="post"
            style={{ display: 'grid', gap: theme.space[3], marginTop: theme.space[5] }}
          >
            <TextInput
              label="Email"
              value={email}
              onChange={setEmail}
              placeholder="you@example.com"
              type="email"
              name="email"
              autoComplete="email"
              required
            />
            <TextInput
              label="Password"
              value={password}
              onChange={setPassword}
              placeholder="••••••••"
              type="password"
              name="password"
              autoComplete="current-password"
              required
            />
            {error ? (
              <p
                style={{
                  margin: 0,
                  padding: '10px 12px',
                  background: theme.colors.dangerSoft,
                  border: `1px solid #e5b8b0`,
                  color: theme.colors.danger,
                  borderRadius: theme.radii.md,
                  fontSize: 13,
                }}
              >
                {error}
              </p>
            ) : null}
            <ActionButton
              label={loading ? 'Signing in…' : 'Sign in'}
              type="submit"
              disabled={loading}
              loading={loading}
              size="lg"
            />
          </form>

          <p
            style={{
              marginTop: theme.space[5],
              textAlign: 'center',
              fontSize: 13,
              color: theme.colors.muted,
            }}
          >
            New here?{' '}
            <Link
              to="/register"
              style={{
                color: theme.colors.accent,
                fontWeight: theme.fontWeight.semibold,
                textDecoration: 'none',
              }}
            >
              Create an account
            </Link>
          </p>
        </div>
      </section>
    </div>
  )
}

export default LoginPage
