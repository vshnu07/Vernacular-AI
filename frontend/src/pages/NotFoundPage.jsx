import { ArrowLeft } from 'lucide-react'
import { Link } from 'react-router-dom'

export default function NotFoundPage() {
  return <main className="not-found"><span className="not-found-mark">404</span><p className="eyebrow">A SMALL WRONG TURN</p><h1>We can’t find that page.</h1><p>Let’s head back to a learning space that’s ready to explore.</p><Link className="button button--primary" to="/"><ArrowLeft size={16} /> Back to Vernacular AI</Link></main>
}
