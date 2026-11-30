import { ArrowRight, BookOpen, BrainCircuit, CheckCircle2, Compass, KeyRound, Languages, Sparkles, Star } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { PageHeading } from '../components/PageBits.jsx'
import { apiRequest, getToken } from '../services/api.js'
import LearningBuddy from '../components/LearningBuddy.jsx'

const subjects = [
  { name: 'Mathematics', detail: 'Patterns, numbers & shapes', color: 'peach', mark: '∑', to: '/learn?subject=math' },
  { name: 'Science & EVS', detail: 'Discover the world around you', color: 'mint', mark: '✳', to: '/learn?subject=science' },
  { name: 'English', detail: 'Words, stories & expression', color: 'lavender', mark: 'Aa', to: '/learn?subject=english' },
  { name: 'తెలుగు', detail: 'తెలుగు భాష మరియు కథలు', color: 'yellow', mark: 'అ', to: '/learn?subject=telugu' },
  { name: 'Social Studies', detail: 'People, places & communities', color: 'blue', mark: '⌂', to: '/learn?subject=social' },
]

export default function StudentDashboard() {
  const [dashboard, setDashboard] = useState(null)
  const [profileNotice, setProfileNotice] = useState('')
  const [classCode, setClassCode] = useState('')
  const [classNotice, setClassNotice] = useState('')
  async function updateGrade(event) {
    const grade = Number(event.target.value)
    try { await apiRequest('/students/me/profile', { method: 'PATCH', body: JSON.stringify({ grade }) }); setDashboard((current) => current ? { ...current, grade } : current); setProfileNotice('Class preference saved.') }
    catch (error) { setProfileNotice(error.message) }
  }
  async function joinClassroom(event) {
    event.preventDefault()
    setClassNotice('')
    try {
      const classroom = await apiRequest('/students/me/classroom', { method: 'POST', body: JSON.stringify({ invite_code: classCode }) })
      setDashboard((current) => current ? { ...current, grade: classroom.grade, classroom } : current)
      setClassCode('')
      setClassNotice(`You joined ${classroom.name}. Your teacher can now see your learning progress.`)
    } catch (error) { setClassNotice(error.message) }
  }
  useEffect(() => {
    if (getToken()) apiRequest('/students/me/dashboard').then(setDashboard).catch(() => setDashboard(null))
  }, [])

  return (
    <div className="page-stack">
      {profileNotice && <p role="status" className="prototype-footnote">{profileNotice}</p>}
      <PageHeading eyebrow="YOUR LEARNING SPACE" title={`Welcome, ${dashboard?.name ?? 'learner'}!`} description="Choose something that makes you curious today." action={<label className="class-select">Class <select aria-label="Choose your class" value={dashboard?.grade ?? 3} onChange={updateGrade}>{[1,2,3,4,5].map((grade) => <option key={grade} value={grade}>{grade}</option>)}</select></label>} />
      <section className="dashboard-welcome">
        <div><span className="welcome-spark"><Sparkles size={18} /></span><p className="welcome-kicker">A GOOD PLACE TO BEGIN</p><h2>Every question is<br />a brilliant start.</h2><p>Pick a subject or ask the tutor to explain an idea in a new way.</p><Link to="/tutor" className="button button--primary">Meet your tutor <ArrowRight size={16} /></Link></div>
        <div className="welcome-illustration"><div className="welcome-planet planet-one" aria-hidden="true">✦</div><div className="welcome-planet planet-two" aria-hidden="true">Aa</div><div className="welcome-book" aria-hidden="true"><span>LESSON<br />OF THE DAY</span><strong>How do<br />plants grow?</strong><i>✳</i></div><span className="welcome-star star-one" aria-hidden="true">✳</span><span className="welcome-star star-two" aria-hidden="true">✦</span><LearningBuddy size="dashboard" /></div>
      </section>

      <div className="section-heading"><div><p className="eyebrow">FIND YOUR NEXT IDEA</p><h2>Explore a subject</h2></div><Link className="text-link" to="/learn">All learning topics <ArrowRight size={15} /></Link></div>
      <div className="subject-grid">{subjects.map((subject) => <Link to={subject.to} className="subject-card" key={subject.name}><span className={`subject-mark subject-mark--${subject.color}`}>{subject.mark}</span><span className="subject-card__name">{subject.name}</span><span className="subject-card__detail">{subject.detail}</span><ArrowRight className="subject-arrow" size={16} /></Link>)}</div>

      <section className="student-classroom"><div className="student-classroom__heading"><span className="educator-icon educator-icon--green"><KeyRound size={18} /></span><div><p className="eyebrow">LEARN TOGETHER</p><h2>{dashboard?.classroom ? `Your classroom: ${dashboard.classroom.name}` : 'Join your classroom'}</h2><p>{dashboard?.classroom ? `You are connected to Class ${dashboard.classroom.grade}. Your teacher can see your saved topic progress and quiz scores.` : 'Ask your teacher for a class code, then enter it here to share your learning progress with them.'}</p></div></div><form className="classroom-join-form" onSubmit={joinClassroom}><label htmlFor="class-join-code">Class code</label><input id="class-join-code" value={classCode} onChange={(event) => setClassCode(event.target.value.toUpperCase())} minLength={6} maxLength={12} autoCapitalize="characters" autoComplete="off" required placeholder="Enter the code from your teacher" /><button className="button button--primary" type="submit">Join class <ArrowRight size={15} /></button></form>{classNotice && <p className="classroom-join-notice" role="status">{classNotice}</p>}</section>

      <div className="dashboard-lower">
        <section className="progress-card"><div className="section-heading"><div><p className="eyebrow">YOUR JOURNEY</p><h2>Learning progress</h2></div><span className="progress-icon"><Star size={17} /></span></div>{dashboard?.topic_progress?.length || dashboard?.recent_quizzes?.length ? <div className="saved-progress"><strong>{dashboard.completed_topics} topics completed</strong><p>Average mastery across your active topics: {Math.round(dashboard.average_mastery * 100)}%</p>{dashboard.topic_progress?.length > 0 && <div className="topic-progress-list"><h3>Your topics</h3>{dashboard.topic_progress.map((topic) => <div className="topic-progress-item" key={`${topic.subject}-${topic.topic}`}><div className="topic-progress-heading"><span>{topic.is_completed && <CheckCircle2 size={14} />}<span><strong>{topic.topic}</strong><small>{topic.subject}</small></span></span><b>{topic.mastery_percentage}%</b></div><div className="topic-progress-track" role="progressbar" aria-label={`${topic.topic} mastery`} aria-valuemin="0" aria-valuemax="100" aria-valuenow={topic.mastery_percentage}><span style={{ width: `${topic.mastery_percentage}%` }} /></div><small>{topic.is_completed ? 'Completed' : 'In progress'}</small></div>)}</div>}{dashboard.recent_quizzes?.length > 0 && <div className="quiz-progress-list"><h3>Recent quiz scores</h3>{dashboard.recent_quizzes.map((quiz, index) => <p key={`${quiz.title}-${quiz.created_at}-${index}`}><span>{quiz.title}</span><strong>{quiz.score}%</strong></p>)}</div>}<Link className="text-link" to="/learn">Keep learning <ArrowRight size={15} /></Link></div> : <div className="empty-progress"><span className="empty-progress-icon"><Compass size={21} /></span><strong>Your story starts here</strong><p>Complete a lesson or quiz to see your learning progress here.</p><Link className="text-link" to="/learn">Choose your first lesson <ArrowRight size={15} /></Link></div>}</section>
        <section className="quick-start"><p className="eyebrow">QUICK START</p><h2>What would you like to do?</h2><div className="quick-links"><Link to="/translate"><Languages size={17} /><span>Translate a phrase</span><ArrowRight size={15} /></Link><Link to="/quiz"><BrainCircuit size={17} /><span>Try a practice quiz</span><ArrowRight size={15} /></Link><Link to="/learn"><BookOpen size={17} /><span>Browse lessons</span><ArrowRight size={15} /></Link></div></section>
      </div>
      <p className="prototype-footnote">Sample lessons are ready. Account details and saved quiz progress are loaded from the local API when you sign in; personalized recommendations will use more activity over time.</p>
    </div>
  )
}
