import { ArrowRight, LockKeyhole } from 'lucide-react'
import { Link } from 'react-router-dom'

export function PageHeading({ eyebrow, title, description, action }) {
  return (
    <div className="page-heading">
      <div>
        {eyebrow && <p className="eyebrow">{eyebrow}</p>}
        <h1>{title}</h1>
        {description && <p className="page-description">{description}</p>}
      </div>
      {action}
    </div>
  )
}

export function StatusNote({ children, tone = 'neutral' }) {
  return <div className={`status-note status-note--${tone}`} role="status">{children}</div>
}

export function LockedFeature({ title, description }) {
  return (
    <section className="locked-feature">
      <span className="locked-feature__icon"><LockKeyhole size={19} /></span>
      <div>
        <h3>{title}</h3>
        <p>{description}</p>
      </div>
      <span className="feature-tag">Backend phase</span>
    </section>
  )
}

export function FeatureCard({ icon: Icon, title, description, to, tone = 'green', tag }) {
  return (
    <Link className="feature-card" to={to}>
      <span className={`feature-card__icon feature-card__icon--${tone}`}><Icon size={21} /></span>
      {tag && <span className="feature-card__tag">{tag}</span>}
      <h3>{title}</h3>
      <p>{description}</p>
      <span className="text-link">Open <ArrowRight size={15} /></span>
    </Link>
  )
}
