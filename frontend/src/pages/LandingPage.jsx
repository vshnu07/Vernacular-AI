import { ArrowDown, ArrowRight, BookOpen, Languages, Mic2, ShieldCheck, Sparkles, Volume2 } from 'lucide-react'
import { Link } from 'react-router-dom'
import LearningBuddy from '../components/LearningBuddy.jsx'

const highlights = [
  { icon: Sparkles, title: 'A patient AI tutor', body: 'Explore school topics with explanations shaped for young learners.' },
  { icon: Languages, title: 'Learn across languages', body: 'Switch between English and Telugu as you learn.' },
  { icon: Mic2, title: 'Speak and listen', body: 'Speech tools are planned for supported English and Telugu workflows.' },
]

export default function LandingPage() {
  return (
    <div className="landing">
      <header className="landing-header">
        <Link className="brand" to="/"><span className="brand-mark">v.</span><span>vernacular<span className="brand-light"> ai</span></span></Link>
        <nav className="landing-nav" aria-label="Main navigation">
          <a href="#how-it-works">How it works</a><a href="#languages">Languages</a>
          <Link className="button button--quiet" to="/login">Sign in</Link>
          <Link className="button button--primary button--small" to="/register">Get started <ArrowRight size={16} /></Link>
        </nav>
      </header>

      <main>
        <section className="hero-section">
          <div className="hero-copy">
            <div className="hero-kicker"><span className="kicker-dot" /> MADE FOR CURIOUS MINDS</div>
            <h1>Big ideas feel closer <span>in your language.</span></h1>
            <p className="hero-description">A friendly learning space for primary students to explore school topics in English and Telugu, one question at a time.</p>
            <div className="hero-actions"><Link className="button button--primary" to="/register">Start learning <ArrowRight size={17} /></Link><a className="text-link hero-secondary" href="#how-it-works">See how it works <ArrowDown size={16} /></a></div>
            <div className="hero-proof"><div className="proof-icon"><ShieldCheck size={17} /></div><span>Designed for children, families and educators</span></div>
          </div>
          <div className="hero-art" aria-label="Illustration of a learning card">
            <div className="art-sun" /><div className="art-orbit art-orbit--one" /><div className="art-orbit art-orbit--two" />
            <div className="lesson-preview">
              <div className="preview-top"><span className="preview-subject"><span className="mini-subject-icon">∑</span> MATHS · CLASS 3</span><span className="preview-dots">•••</span></div>
              <div className="preview-title">Fractions are parts<br />of a whole.</div>
              <div className="fraction-visual"><span className="fraction-whole"><i /><i /><i /><i /></span><span className="fraction-equals">=</span><span className="fraction-label"><strong>1</strong><small>4 equal parts</small></span></div>
              <div className="preview-footer"><span className="avatar-dot">✦</span><span>Let’s learn it together</span><Volume2 size={16} /></div>
            </div>
            <div className="floating-note note-telugu"><span>అ ఆ ఇ</span><small>తెలుగులో నేర్చుకో</small></div>
            <LearningBuddy size="large" />
            <div className="floating-note note-star"><Sparkles size={15} /><span>Curiosity starts here</span></div>
            <div className="art-caption">A little more understood, every day <span>✳</span></div>
          </div>
        </section>

        <section className="language-strip" id="languages"><div className="strip-label">STARTING WITH</div><div className="language-chip"><span className="language-symbol">A</span> English <span className="chip-check">✓</span></div><div className="language-chip"><span className="language-symbol language-symbol--te">అ</span> తెలుగు <span className="chip-check">✓</span></div><p>More languages will be added only after careful testing.</p></section>

        <section className="feature-section">
          <div className="section-intro"><div><p className="eyebrow">A thoughtful way to learn</p><h2>Made for the way<br />children discover.</h2></div><p>Small steps, clear ideas and room for questions. Vernacular AI brings learning tools together in one welcoming place.</p></div>
          <div className="feature-grid">{highlights.map(({ icon: Icon, title, body }, index) => <article className="landing-feature" key={title}><span className={`landing-feature-icon landing-feature-icon--${index}`}><Icon size={21} /></span><h3>{title}</h3><p>{body}</p></article>)}</div>
        </section>

        <section className="how-section" id="how-it-works"><div className="how-copy"><p className="eyebrow eyebrow--light">A simple learning loop</p><h2>Ask. Explore.<br /><span>Understand.</span></h2><p>Choose a school topic, ask a question, and explore an explanation in your preferred language. Teachers can help connect learning to classroom materials.</p><Link className="button button--light" to="/learn">Explore the learning centre <ArrowRight size={16} /></Link></div><div className="steps-list"><div className="step-item"><span>01</span><div><strong>Pick a topic</strong><p>Start with a subject that sparks curiosity.</p></div><BookOpen size={19} /></div><div className="step-item"><span>02</span><div><strong>Learn your way</strong><p>Read, listen, or explore another language.</p></div><Languages size={19} /></div><div className="step-item"><span>03</span><div><strong>Try a little practice</strong><p>Build confidence with a short quiz.</p></div><Sparkles size={19} /></div></div></section>
      </main>

      <footer className="landing-footer"><Link className="brand" to="/"><span className="brand-mark">v.</span><span>vernacular<span className="brand-light"> ai</span></span></Link><p>Learning grows when every child can understand.</p><span>English · తెలుగు</span></footer>
    </div>
  )
}
