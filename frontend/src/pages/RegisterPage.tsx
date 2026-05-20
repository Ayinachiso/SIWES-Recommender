// This is the sign-up page for brand new users. It looks the same
// as the sign-in page but the form here creates the account. After
// the account is made we log them in right away so they don't have
// to type their password again, and we drop them on the dashboard.
import React, { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { apiFetch, LoginResponse, RegisterResponse } from '../services/api'
import { ActionButton } from '../components/ActionButton'
import { TextInput } from '../components/TextInput'
import { Heading } from '../components/Heading'
import { SectionLabel } from '../components/SectionLabel'
import { theme } from '../theme'
import { useAuth } from '../state/AuthContext'

const RegisterPage: React.FC = () => {
  const navigate = useNavigate()
  const { login } = useAuth()
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault()
    setError(null)
    setLoading(true)
    try {
      await apiFetch<RegisterResponse>(
        '/auth/register',
        { method: 'POST', body: JSON.stringify({ full_name: fullName, email, password }) },
        false,
      )
      const loginData = await apiFetch<LoginResponse>(
        '/auth/login',
        { method: 'POST', body: JSON.stringify({ email, password }) },
        false,
      )
      await login(loginData.access_token)
      navigate('/dashboard')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Registration failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div
      style={{
        minHeight: '100vh',
        display: 'grid',
        // Two columns on desktop, single column on narrow viewports.
        gridTemplateColumns: 'repeat(auto-fit, minmax(380px, 1fr))',
        background: theme.colors.canvas,
      }}
    >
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
            SIWES Recommender
          </span>
        </div>

        <div style={{ maxWidth: 460 }}>
          <SectionLabel>Join the platform</SectionLabel>
          <Heading level="display" style={{ marginTop: theme.space[3] }}>
            Build your placement profile in under five minutes.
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
            Tell us about your department, the skills you have today, and the industries
            and cities you're aiming for. We'll surface the SIWES-eligible Nigerian
            companies that match, ranked, scored, and explained.
          </p>
        </div>

        <p style={{ fontSize: 12, color: theme.colors.muted }}>
          Final-year project · College of Science &amp; Technology
        </p>
      </aside>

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
            maxWidth: 460,
            background: theme.colors.surface,
            borderRadius: theme.radii.xl,
            border: `1px solid ${theme.colors.border}`,
            boxShadow: theme.shadow.raised,
            padding: theme.space[6],
          }}
        >
          <SectionLabel>Create your account</SectionLabel>
          <Heading level="h1" style={{ marginTop: 6 }}>
            Get started
          </Heading>
          <p
            style={{
              marginTop: theme.space[2],
              color: theme.colors.muted,
              fontSize: 14,
              lineHeight: theme.lineHeight.base,
            }}
          >
            Free, secure, and tied to your matric number once you complete your profile.
          </p>

          {/*
            method="post" + named inputs + autoComplete hints tell the browser
            this is a real signup form. After you submit, Chrome / Edge / Safari
            will offer to save the credentials so the next visit autofills.
          */}
          <form
            onSubmit={handleSubmit}
            method="post"
            style={{ display: 'grid', gap: theme.space[3], marginTop: theme.space[5] }}
          >
            <TextInput
              label="Full name"
              value={fullName}
              onChange={setFullName}
              placeholder="Ada Lovelace"
              name="name"
              autoComplete="name"
              required
            />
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
              hint="At least 8 characters."
              name="password"
              autoComplete="new-password"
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
              label={loading ? 'Creating…' : 'Create account'}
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
            Already have an account?{' '}
            <Link
              to="/login"
              style={{
                color: theme.colors.accent,
                fontWeight: theme.fontWeight.semibold,
                textDecoration: 'none',
              }}
            >
              Sign in
            </Link>
          </p>
        </div>
      </section>
    </div>
  )
}

export default RegisterPage
