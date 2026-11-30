import { ArrowLeft, ArrowRight, BookOpen, Check } from 'lucide-react'
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { StatusNote } from '../components/PageBits.jsx'
import { apiRequest, saveToken } from '../services/api.js'

export default function AuthPage({ mode }) {
  const isRegister = mode === 'register'
  const [notice, setNotice] = useState('')
  const [role, setRole] = useState('student')
  const [submitting, setSubmitting] = useState(false)
  const navigate = useNavigate()

  async function handleSubmit(event) {
    event.preventDefault()
    setNotice('')
    setSubmitting(true)
    const form = new FormData(event.currentTarget)
    const payload = { email: form.get('email'), password: form.get('password') }
    if (isRegister) Object.assign(payload, { name: form.get('name'), role, preferred_language: form.get('language') })
    try {
      const result = await apiRequest(isRegister ? '/auth/register' : '/auth/login', { method: 'POST', body: JSON.stringify(payload) })
      saveToken(result.access_token)
      navigate(result.user.role === 'admin' ? '/admin' : result.user.role === 'teacher' ? '/teacher' : '/app', { replace: true })
    } catch (error) {
      setNotice(error.message === 'Failed to fetch' ? 'The backend is offline. Start FastAPI in another terminal, then try again.' : error.message)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <main className="auth-page">
      <section className="auth-panel">
        <Link className="brand" to="/"><span className="brand-mark">v.</span><span>vernacular<span className="brand-light"> ai</span></span></Link>
        <Link className="back-link" to="/"><ArrowLeft size={15} /> Back to home</Link>
        <div className="auth-heading"><p className="eyebrow">{isRegister ? 'YOUR LEARNING JOURNEY' : 'WELCOME BACK'}</p><h1>{isRegister ? 'Let’s get started.' : 'Good to see you.'}</h1><p>{isRegister ? 'Create a learner profile to make space for curiosity.' : 'Sign in to continue exploring and learning.'}</p></div>
        <form className="auth-form" onSubmit={handleSubmit}>
          {isRegister && <label>What should we call you?<input name="name" required maxLength={60} autoComplete="name" placeholder="Your first name" /></label>}
          <label>Email address<input name="email" required type="email" autoComplete="email" placeholder="you@example.com" /></label>
          <label>Password<input name="password" required type="password" minLength={10} autoComplete={isRegister ? 'new-password' : 'current-password'} placeholder={isRegister ? 'At least 10 characters' : 'Enter your password'} /></label>
          {isRegister && <><fieldset className="role-select"><legend>I am joining as</legend>{['student', 'teacher'].map((option) => <button className={`role-option${role === option ? ' role-option--selected' : ''}`} key={option} type="button" onClick={() => setRole(option)}>{role === option && <Check size={14} />}{option[0].toUpperCase() + option.slice(1)}</button>)}</fieldset><label>Preferred learning language<select name="language" defaultValue="en"><option value="en">English</option><option value="te">Telugu · తెలుగు</option></select></label></>}
          <button className="button button--primary auth-submit" type="submit" disabled={submitting}>{submitting ? 'Please wait…' : isRegister ? 'Create learner profile' : 'Sign in'} <ArrowRight size={16} /></button>
        </form>
        {notice && <StatusNote tone="warm">{notice}</StatusNote>}
        <p className="auth-switch">{isRegister ? 'Already have an account?' : 'New to Vernacular AI?'} <Link to={isRegister ? '/login' : '/register'}>{isRegister ? 'Sign in' : 'Create a profile'}</Link></p>
        <div className="auth-privacy"><BookOpen size={16} /><span>We’ll keep student profiles minimal and only collect what learning requires.</span></div>
      </section>
      <aside className="auth-aside"><div className="auth-aside-mark">“</div><p>When children can learn in a language that feels like home, new ideas feel possible.</p><span>VERNACULAR AI · ENGLISH + తెలుగు</span><div className="auth-aside-pattern">అ · A · అ · A · అ</div></aside>
    </main>
  )
}
