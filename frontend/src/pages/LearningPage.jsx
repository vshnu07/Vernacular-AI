import { useEffect, useMemo, useState } from 'react'
import { ArrowRight, BookOpen, CheckCircle2, Clock3, Leaf, Sparkles, Star } from 'lucide-react'
import { Link, useSearchParams } from 'react-router-dom'
import { PageHeading, StatusNote } from '../components/PageBits.jsx'
import { apiRequest, getToken } from '../services/api.js'

const subjectTone = { Mathematics: ['∑', 'peach'], 'Science & Environmental Studies': ['✳', 'mint'], English: ['Aa', 'lavender'], Telugu: ['అ', 'yellow'], 'Social Studies': ['⌂', 'blue'] }

export default function LearningPage() {
  const [params, setParams] = useSearchParams()
  const [lessons, setLessons] = useState([])
  const [selected, setSelected] = useState(null)
  const [loading, setLoading] = useState(true)
  const [notice, setNotice] = useState('')
  const [done, setDone] = useState(false)
  const [loadError, setLoadError] = useState('')
  const [retryCount, setRetryCount] = useState(0)
  const [grade, setGrade] = useState(3)
  const filter = params.get('subject') ?? 'all'
  useEffect(() => {
    let cancelled = false
    const gradeRequest = getToken()
      ? apiRequest('/students/me/dashboard').then((profile) => profile.grade ?? 3).catch(() => 3)
      : Promise.resolve(3)
    gradeRequest
      .then((studentGrade) => {
        if (cancelled) return null
        setGrade(studentGrade)
        return apiRequest(`/lessons?grade=${studentGrade}`)
      })
      .then((result) => { if (!cancelled && result) setLessons(result) })
      .catch((error) => { if (!cancelled) setLoadError(error.message) })
      .finally(() => { if (!cancelled) setLoading(false) })
    return () => { cancelled = true }
  }, [retryCount])
  const filtered = useMemo(() => filter === 'all' ? lessons : lessons.filter((lesson) => lesson.subject.toLowerCase().includes(filter)), [filter, lessons])
  async function completeLesson() {
    if (!getToken()) {
      setNotice('Sign in to save lesson progress to your profile.')
      return
    }
    try {
      await apiRequest(`/students/me/lessons/${selected.id}/complete`, { method: 'POST' })
      setDone(true)
      setSelected({ ...selected, is_completed: true })
      setLessons((items) => items.map((lesson) => lesson.topic_id === selected.topic_id ? { ...lesson, is_completed: true } : lesson))
      setNotice('Progress saved to your student profile.')
    }
    catch (error) { setNotice(error.message) }
  }
  return <div className="page-stack">
    <PageHeading eyebrow="A LITTLE LEARNING, A LOT OF WONDER" title="Learning centre" description={`Browse the starter lessons currently available for Class ${grade}. Each lesson is labelled with its source.`} />
    {notice && <StatusNote tone="warm">{notice}</StatusNote>}
    {loading ? <p role="status">Loading lessons…</p> : loadError ? <div className="empty-state"><BookOpen size={24} /><h2>We couldn’t load the lessons</h2><p>{loadError}</p><button className="button button--quiet" type="button" onClick={() => { setLoading(true); setLoadError(''); setRetryCount((count) => count + 1) }}>Try again</button></div> : selected ? <section className="translator-card"><button className="text-link" type="button" onClick={() => { setSelected(null); setDone(false); setNotice('') }}>← Back to lessons</button><p className="eyebrow">{selected.subject} · CLASS {selected.grade}</p><h2>{selected.title}</h2><p style={{ whiteSpace: 'pre-wrap', lineHeight: 1.8 }}>{selected.content}</p><p className="lesson-topic"><BookOpen size={14} /> Source: {selected.source_label || 'Not provided'}</p>{getToken() ? <button className="button button--primary" type="button" onClick={completeLesson} disabled={done}>{done ? <CheckCircle2 size={16} /> : <Star size={16} />}{done ? 'Completed' : 'Mark lesson complete'}</button> : <Link className="button button--primary" to="/login">Sign in to save progress</Link>}</section> : <>
      <div className="lesson-toolbar"><div className="filter-pills" aria-label="Filter lessons by subject">{[['all', 'All subjects'], ['mathematics', 'Maths'], ['science', 'Science'], ['english', 'English'], ['telugu', 'తెలుగు'], ['social', 'Social studies']].map(([value, label]) => <button type="button" key={value} onClick={() => setParams(value === 'all' ? {} : { subject: value })} className={`filter-pill${filter === value ? ' filter-pill--active' : ''}`}>{label}</button>)}</div><span className="lesson-count">{filtered.length} lessons</span></div>
      {filtered.length ? <div className="lesson-grid">{filtered.map((lesson) => { const [mark, tone] = subjectTone[lesson.subject] ?? ['✦', 'blue']; return <article className="lesson-card" key={lesson.id}><div className={`lesson-art lesson-art--${tone}`}><span className="lesson-art-mark">{mark}</span><span className="lesson-art-tag">{lesson.subject}</span><Sparkles className="lesson-art-spark" size={20} /></div><div className="lesson-card-body"><div className="lesson-meta"><span><Star size={13} /> Class {lesson.grade}</span><span>{lesson.is_completed ? <><CheckCircle2 size={13} /> Completed</> : <><Clock3 size={13} /> Starter</>}</span></div><h2>{lesson.title}</h2><p>{lesson.content.slice(0, 110)}…</p><span className="lesson-topic"><Leaf size={13} /> {lesson.source_label ?? 'Source not specified'}</span><button className="lesson-open" type="button" onClick={() => { setSelected(lesson); setDone(lesson.is_completed); setNotice('') }}>Open lesson <ArrowRight size={15} /></button></div></article> })}</div> : <div className="empty-state"><BookOpen size={24} /><h2>No starter lessons for Class {grade}</h2><p>Class 3 currently has 15 starter lessons across all five subjects. The Telugu lessons are app-authored drafts that need fluent-speaker review.</p><button className="button button--quiet" type="button" onClick={() => setParams({})}>Show all subjects</button></div>}
    </>}
    <div className="learning-note"><Sparkles size={18} /><p><strong>About these lessons</strong><br />Starter content is authored for this app; it is not a government textbook or a textbook citation.</p><Link to="/quiz" className="text-link">Try a practice quiz <ArrowRight size={15} /></Link></div>
  </div>
}
