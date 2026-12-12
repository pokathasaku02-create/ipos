import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from './useAuth'
import './App.css'

const heroSlides = [
  { src: '/images/lmps-parade.webp', label: 'Police parade' },
  { src: '/images/hero-mounted-police.jpeg', label: 'Mounted police' },
  { src: '/images/hero-community-policing.jpeg', label: 'Community policing' },
  { src: '/images/hero-police-rescue.jpg', label: 'Police rescue operations' },
  { src: '/images/hero-police-vehicles.png', label: 'Police vehicles' },
]

const COPYRIGHT_YEAR = 2026

const navigation = [
  { label: 'Home', href: '#home' },
  { label: 'About IPOS', href: '#about' },
  { label: 'Report a crime', href: '#reporting' },
  { label: 'Public alerts', href: '#alerts' },
  { label: 'Police stations', href: '#stations' },
  { label: 'Help', href: '#help' },
]

function HomePage() {
  const [menuOpen, setMenuOpen] = useState(false)
  const [activeHeroSlide, setActiveHeroSlide] = useState(0)
  const [heroPaused, setHeroPaused] = useState(false)

  const [isSubmitting, setIsSubmitting] = useState(false)
  const [loginError, setLoginError] = useState('')
  const { login } = useAuth()
  const navigate = useNavigate()

  async function handleLogin(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    const formData = new FormData(event.currentTarget)
    const email = String(formData.get('email') ?? '').trim()
    const password = String(formData.get('password') ?? '')

    setIsSubmitting(true)
    setLoginError('')

    try {
      const response = await fetch('/api/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password }),
      })

      if (response.status === 401) {
        setLoginError('Invalid email or password.')
        return
      }

      if (!response.ok) {
        setLoginError('IPOS could not complete the sign-in request. Please try again.')
        return
      }

      const data: {
        access_token?: unknown
        token_type?: unknown
        must_change_password?: unknown
      } =
        await response.json()

      if (
        typeof data.access_token !== 'string' ||
        data.token_type !== 'bearer' ||
        typeof data.must_change_password !== 'boolean'
      ) {
        setLoginError('The server returned an unexpected sign-in response.')
        return
      }

      const profileResponse = await fetch('/api/auth/me', {
        headers: { Authorization: `Bearer ${data.access_token}` },
      })

      if (!profileResponse.ok) {
        setLoginError(
          'IPOS could not verify your account profile. Please try signing in again.'
        )
        return
      }

      const profile: {
        account_id?: unknown
        person_id?: unknown
        email?: unknown
        role?: unknown
      } = await profileResponse.json()

      const validRoles = [
        'CITIZEN',
        'OFFICER',
        'SUPERVISOR',
        'ADMINISTRATOR',
      ]

      if (
        typeof profile.account_id !== 'number' ||
        typeof profile.person_id !== 'number' ||
        typeof profile.email !== 'string' ||
        typeof profile.role !== 'string' ||
        !validRoles.includes(profile.role)
      ) {
        setLoginError('IPOS returned an invalid account profile.')
        return
      }

      login(data.access_token, {
        account_id: profile.account_id,
        person_id: profile.person_id,
        email: profile.email,
        role: profile.role as
          | 'CITIZEN'
          | 'OFFICER'
          | 'SUPERVISOR'
          | 'ADMINISTRATOR',
      }, data.must_change_password)

      const destinations = {
        CITIZEN: '/citizen',
        OFFICER: '/officer',
        SUPERVISOR: '/supervisor',
        ADMINISTRATOR: '/administrator',
      } as const

      navigate(
        data.must_change_password
          ? '/change-password'
          : destinations[profile.role as keyof typeof destinations],
        { replace: true },
      )
    } catch {
      setLoginError(
        'Unable to connect to IPOS. Check that the backend is running and try again.'
      )
    } finally {
      setIsSubmitting(false)
    }
  }


  useEffect(() => {
    if (heroPaused) return

    const timer = window.setInterval(() => {
      setActiveHeroSlide((current) => (current + 1) % heroSlides.length)
    }, 6000)

    return () => window.clearInterval(timer)
  }, [heroPaused])


  return (
    <div className="site-shell">
      <div className="top-strip">
        <div className="container top-strip-inner">
          <span>LESOTHO MOUNTED POLICE SERVICE</span>
          <span>Integrated Police Operations System</span>
        </div>
      </div>

      <header className="site-header">
        <div className="container header-inner">
          <a className="brand" href="#home" aria-label="IPOS home">
            <img className="brand-crest" src="/images/lmps-crest.png" alt="Lesotho Mounted Police Service crest" />
            <div className="brand-copy">
              <strong>POLICE OPERATIONS</strong>
              <span>INTEGRATED OPERATIONS SYSTEM</span>
            </div>
          </a>

          <button
            className="menu-toggle"
            onClick={() => setMenuOpen(!menuOpen)}
            aria-label="Toggle navigation"
            aria-expanded={menuOpen}
          >
            <span />
            <span />
            <span />
          </button>

          <nav className={menuOpen ? 'main-nav open' : 'main-nav'}>
            {navigation.map((item) => (
              <a
                key={item.label}
                href={item.href}
                onClick={() => setMenuOpen(false)}
              >
                {item.label}
              </a>
            ))}
            <a className="nav-signin" href="#sign-in" onClick={() => setMenuOpen(false)}>
              Sign in <span aria-hidden="true">→</span>
            </a>
          </nav>
        </div>
      </header>

      <main>
        <section
          className="hero"
          id="home"
          onMouseEnter={() => setHeroPaused(true)}
          onMouseLeave={() => setHeroPaused(false)}
          onFocusCapture={() => setHeroPaused(true)}
          onBlurCapture={(event) => {
            if (!event.currentTarget.contains(event.relatedTarget as Node | null)) {
              setHeroPaused(false)
            }
          }}
        >
          <div
            key={activeHeroSlide}
            className="hero-background"
            style={{ backgroundImage: `url("${heroSlides[activeHeroSlide].src}")` }}
            role="img"
            aria-label={heroSlides[activeHeroSlide].label}
          />
          <div className="hero-shade" />
          <div className="container hero-content">
            <div className="hero-copy">
              <span className="eyebrow hero-eyebrow">LESOTHO MOUNTED POLICE SERVICE</span>
              <h1>Serving Lesotho.<br />Protecting our<br />communities.</h1>
              <p>
                A connected police operations platform designed to support
                public services, strengthen coordination and improve access
                to policing information.
              </p>
              <div className="hero-actions">
                <a className="button button-gold" href="#reporting">How to report a crime</a>
                <a className="hero-link" href="#about">Discover IPOS <span>→</span></a>
              </div>
            </div>

            <div className="hero-panel">
              <span className="panel-kicker">INTEGRATED POLICE OPERATIONS</span>
              <div className="panel-rule" />
              <h2>One service.<br />Connected operations.</h2>
              <p>
                Bringing operational information and services together
                through a secure, coordinated system.
              </p>
              <a href="#about" className="panel-link">Explore the system <span>→</span></a>
            </div>
          </div>
          <div className="hero-slideshow-controls" aria-label="Hero slideshow controls">
            <button
              type="button"
              className="hero-slide-arrow"
              aria-label="Previous photograph"
              onClick={() => setActiveHeroSlide((current) =>
                (current - 1 + heroSlides.length) % heroSlides.length
              )}
            >
              ‹
            </button>
            <div className="hero-slide-dots" aria-label="Choose a photograph">
              {heroSlides.map((slide, index) => (
                <button
                  key={slide.src}
                  type="button"
                  className={index === activeHeroSlide ? 'hero-slide-dot active' : 'hero-slide-dot'}
                  aria-label={`Show ${slide.label}`}
                  aria-current={index === activeHeroSlide ? 'true' : undefined}
                  onClick={() => setActiveHeroSlide(index)}
                />
              ))}
            </div>
            <button
              type="button"
              className="hero-slide-arrow"
              aria-label="Next photograph"
              onClick={() => setActiveHeroSlide((current) =>
                (current + 1) % heroSlides.length
              )}
            >
              ›
            </button>
          </div>
          <div className="hero-bottom">
            <div className="container hero-bottom-inner">
              <span>INTEGRITY</span><i />
              <span>PROFESSIONALISM</span><i />
              <span>SERVICE</span>
            </div>
          </div>
        </section>

        <section className="quick-services">
          <div className="container service-grid">
            <a className="service-item" href="#reporting">
              <span className="service-icon">01</span>
              <span className="service-text">
                <strong>Report a crime</strong>
                <small>Learn how to submit a report</small>
              </span>
              <span className="service-arrow">→</span>
            </a>
            <a className="service-item" href="#alerts">
              <span className="service-icon">02</span>
              <span className="service-text">
                <strong>Public alerts</strong>
                <small>Official public announcements</small>
              </span>
              <span className="service-arrow">→</span>
            </a>
            <a className="service-item" href="#stations">
              <span className="service-icon">03</span>
              <span className="service-text">
                <strong>Find a station</strong>
                <small>Police station information</small>
              </span>
              <span className="service-arrow">→</span>
            </a>
            <a className="service-item" href="#sign-in">
              <span className="service-icon">04</span>
              <span className="service-text">
                <strong>Account access</strong>
                <small>Sign in to access your services</small>
              </span>
              <span className="service-arrow">→</span>
            </a>
          </div>
        </section>

        <section className="section section-pale" id="about">
          <div className="container about-grid">
            <div className="section-intro">
              <span className="eyebrow">ABOUT THE SYSTEM</span>
              <h2>Modern policing.<br /><span>Connected services.</span></h2>
              <div className="gold-line" />
            </div>
            <div className="about-copy">
              <p className="lead">
                The Integrated Police Operations System (IPOS) is being
                developed to support the digital transformation of police
                operations in Lesotho.
              </p>
              <p>
                The platform is designed to bring relevant services and
                operational workflows into one secure environment, supporting
                coordination between authorised police personnel and access
                to appropriate public services.
              </p>
              <a className="text-link" href="#help">Learn more about IPOS <span>→</span></a>
            </div>
          </div>
        </section>

        <section className="section section-white" id="reporting">
          <div className="container">
            <div className="section-heading">
              <div>
                <span className="eyebrow">ACCESSING POLICE SERVICES</span>
                <h2>How reporting works</h2>
                <p>Understand the steps involved in submitting an operational report.</p>
              </div>
              <a className="text-link" href="#sign-in">Get started <span>→</span></a>
            </div>
            <div className="steps-grid">
              <article className="step-card">
                <span className="step-number">01</span>
                <h3>Create an account</h3>
                <p>Register for an account to access services that require authentication.</p>
              </article>
              <article className="step-card">
                <span className="step-number">02</span>
                <h3>Submit information</h3>
                <p>Provide the relevant details through the appropriate reporting service.</p>
              </article>
              <article className="step-card">
                <span className="step-number">03</span>
                <h3>Follow the process</h3>
                <p>Use the available account services to follow information associated with your submission.</p>
              </article>
            </div>
          </div>
        </section>

        <section className="section section-pale" id="alerts">
          <div className="container">
            <div className="section-heading">
              <div>
                <span className="eyebrow">PUBLIC INFORMATION</span>
                <h2>News and public alerts</h2>
                <p>Official information made available for public awareness.</p>
              </div>
            </div>
            <div className="empty-notice">
              <div className="notice-mark">i</div>
              <div>
                <strong>Public announcements will appear here</strong>
                <p>Only verified information approved for public release will be displayed in this section.</p>
              </div>
            </div>
          </div>
        </section>

        <section className="section section-white" id="stations">
          <div className="container station-banner">
            <div>
              <span className="eyebrow">POLICE STATION DIRECTORY</span>
              <h2>Find police station information</h2>
              <p>Station locations and contact information will be published here once verified.</p>
            </div>
            <span className="station-symbol" aria-hidden="true">⌖</span>
          </div>
        </section>

        <section className="section sign-in-section" id="sign-in">
          <div className="container sign-in-grid">
            <div>
              <span className="eyebrow">SECURE ACCOUNT ACCESS</span>
              <h2>Access your<br />IPOS account.</h2>
              <p>
                Sign in to access the services and information available
                to your account.
              </p>
            </div>
            <div className="sign-in-card">
              <h3>Sign in to IPOS</h3>
              <p>Use your registered account credentials.</p>
              <form onSubmit={handleLogin}>
                <label htmlFor="email">Email address</label>
                <input
                  id="email"
                  name="email"
                  type="email"
                  autoComplete="username"
                  placeholder="Enter your email address"
                  required
                  disabled={isSubmitting}
                />
                <label htmlFor="password">Password</label>
                <input
                  id="password"
                  name="password"
                  type="password"
                  autoComplete="current-password"
                  placeholder="Enter your password"
                  required
                  disabled={isSubmitting}
                />
                <button
                  className="button button-navy"
                  type="submit"
                  disabled={isSubmitting}
                >
                  {isSubmitting ? 'Signing in...' : 'Sign in'}
                  <span>→</span>
                </button>
              </form>
              {loginError && (
                <p className="form-feedback form-error" role="alert">
                  {loginError}
                </p>
              )}
              <small className="form-note">
                Your sign-in is verified by the secure IPOS authentication service.
              </small>
            </div>
          </div>
        </section>

        <section className="help-strip" id="help">
          <div className="container help-inner">
            <div>
              <span className="eyebrow">NEED ASSISTANCE?</span>
              <h2>We are here to help.</h2>
              <p>Find guidance on using IPOS and accessing its services.</p>
            </div>
            <a className="button button-outline" href="mailto:">Help and information <span>→</span></a>
          </div>
        </section>
      </main>

      <footer className="site-footer">
        <div className="container footer-main">
          <div className="footer-brand">
            <img className="footer-crest" src="/images/lmps-crest.png" alt="Lesotho Mounted Police Service crest" />
            <strong>INTEGRATED POLICE<br />OPERATIONS SYSTEM</strong>
            <p>Supporting connected and coordinated police operations in Lesotho.</p>
          </div>
          <div className="footer-column">
            <h3>Explore</h3>
            <a href="#about">About IPOS</a>
            <a href="#reporting">How reporting works</a>
            <a href="#alerts">Public alerts</a>
          </div>
          <div className="footer-column">
            <h3>Services</h3>
            <a href="#reporting">Report a crime</a>
            <a href="#stations">Police stations</a>
            <a href="#sign-in">Account access</a>
          </div>
          <div className="footer-column">
            <h3>Information</h3>
            <a href="#help">Help and guidance</a>
            <a href="#help">Privacy information</a>
            <a href="#help">Accessibility</a>
          </div>
        </div>
        <div className="footer-bottom">
          <div className="container footer-bottom-inner">
            <span>© {COPYRIGHT_YEAR} Integrated Police Operations System</span>
            <span>Lesotho Mounted Police Service</span>
          </div>
        </div>
      </footer>
    </div>
  )
}

export default HomePage
