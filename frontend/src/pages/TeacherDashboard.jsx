import { useEffect, useState } from 'react'
import { BookOpenCheck, Copy, FileUp, Users, ChartNoAxesCombined, ClipboardList, RefreshCw, UserRound, Plus } from 'lucide-react'
import { PageHeading, StatusNote } from '../components/PageBits.jsx'
import { apiRequest } from '../services/api.js'
import WorkspaceIllustration from '../components/WorkspaceIllustration.jsx'

export default function TeacherDashboard() {
  const [overview, setOverview] = useState(null)
  const [documents, setDocuments] = useState([])
  const [classrooms, setClassrooms] = useState([])
  const [className, setClassName] = useState('Class 3')
  const [classGrade, setClassGrade] = useState('3')
  const [file, setFile] = useState(null)
  const [grade, setGrade] = useState('3')
  const [notice, setNotice] = useState('')
  const [busy, setBusy] = useState(false)
  async function refresh() {
    const [overviewData, documentData, classroomData] = await Promise.all([apiRequest('/teacher/overview'), apiRequest('/documents'), apiRequest('/teacher/classrooms')])
    setOverview(overviewData); setDocuments(documentData); setClassrooms(classroomData)
  }
  useEffect(() => {
    let current = true
    Promise.all([apiRequest('/teacher/overview'), apiRequest('/documents'), apiRequest('/teacher/classrooms')])
      .then(([overviewData, documentData, classroomData]) => { if (current) { setOverview(overviewData); setDocuments(documentData); setClassrooms(classroomData) } })
      .catch((error) => { if (current) setNotice(error.message) })
    return () => { current = false }
  }, [])
  async function upload(event) {
    event.preventDefault()
    if (!file) { setNotice('Choose a PDF first.'); return }
    const form = new FormData(); form.append('file', file); form.append('grade', grade)
    setBusy(true); setNotice('')
    try { await apiRequest('/documents', { method: 'POST', body: form }); setFile(null); event.currentTarget.reset(); await refresh(); setNotice('PDF uploaded privately. Indexing and admin approval are separate steps.') }
    catch (error) { setNotice(error.message) } finally { setBusy(false) }
  }
  async function createClass(event) {
    event.preventDefault()
    setBusy(true); setNotice('')
    try {
      const created = await apiRequest('/teacher/classrooms', { method: 'POST', body: JSON.stringify({ name: className, grade: Number(classGrade) }) })
      await refresh()
      setNotice(`Class created. Share this join code with students: ${created.invite_code}`)
    } catch (error) { setNotice(error.message) } finally { setBusy(false) }
  }
  async function copyCode(code) {
    try { await navigator.clipboard.writeText(code); setNotice('Class join code copied.') }
    catch { setNotice(`Class join code: ${code}`) }
  }
  async function indexDocument(id) {
    setBusy(true); setNotice('')
    try { await apiRequest(`/documents/${id}/index`, { method: 'POST' }); await refresh(); setNotice('Index built. An admin must approve it before tutor retrieval can use it.') }
    catch (error) { setNotice(error.message) } finally { setBusy(false) }
  }
  return <div className="page-stack">
    <PageHeading eyebrow="TEACHER SPACE" title="Support your classroom" description="Upload a text-based PDF and prepare it for review. It will not be used by the tutor until an admin approves it." action={<button className="button button--quiet" onClick={() => refresh().catch((error) => setNotice(error.message))}><RefreshCw size={15} /> Refresh</button>} />
    {notice && <StatusNote tone="warm">{notice}</StatusNote>}
    <div className="role-banner"><span><BookOpenCheck size={21} /></span><div><strong>{overview?.teacher ?? 'Teacher workspace'}</strong><p>{overview?.message ?? 'Loading your workspace…'}</p></div><WorkspaceIllustration kind="teacher" /></div>
    <section className="classroom-manager"><div className="classroom-manager__intro"><span className="educator-icon educator-icon--green"><Users size={19} /></span><div><p className="eyebrow">CLASSROOM TOOLS</p><h2>Create a class roster</h2><p>Students join with a short code. Their names and learning progress then appear here.</p></div></div><form className="classroom-create-form" onSubmit={createClass}><label>Class name<input required minLength={2} maxLength={100} value={className} onChange={(event) => setClassName(event.target.value)} /></label><label>Grade<select value={classGrade} onChange={(event) => setClassGrade(event.target.value)}>{[1,2,3,4,5].map((n) => <option key={n} value={n}>Class {n}</option>)}</select></label><button className="button button--primary" disabled={busy}><Plus size={15} /> Create class</button></form></section>
    {classrooms.map((classroom) => <section className="classroom-roster" key={classroom.id}><div className="classroom-roster__heading"><div><p className="eyebrow">CLASS {classroom.grade}</p><h2>{classroom.name}</h2><p>{classroom.students.length} {classroom.students.length === 1 ? 'student' : 'students'} joined</p></div><div className="invite-code"><span>STUDENT JOIN CODE</span><strong>{classroom.invite_code}</strong><button type="button" className="button button--quiet button--small" onClick={() => copyCode(classroom.invite_code)}><Copy size={14} /> Copy code</button></div></div>{classroom.students.length ? <div className="roster-table"><div className="roster-table__header"><span>STUDENT</span><span>TOPICS COMPLETED</span><span>AVERAGE MASTERY</span><span>LATEST QUIZ</span></div>{classroom.students.map((student) => <div className="roster-row" key={student.id}><span><UserRound size={16} /><strong>{student.name}</strong></span><span>{student.completed_topics}</span><span><div className="roster-progress"><i style={{ width: `${student.average_mastery}%` }} /></div>{student.average_mastery}%</span><span>{student.latest_quiz_score === null ? 'No quiz yet' : `${student.latest_quiz_score}%`}</span></div>)}</div> : <p className="classroom-empty"><Users size={17} /> No students yet. Give students this code and ask them to enter it in their dashboard.</p>}</section>)}
    <div className="educator-grid"><article><span className="educator-icon educator-icon--green"><Users size={19} /></span><p className="eyebrow">YOUR CLASS</p><h2>Students</h2><p>Create a class above and share its join code. Student progress will appear in that class roster.</p><div className="educator-empty"><Users size={19} /> {classrooms.reduce((total, classroom) => total + classroom.students.length, 0)} linked students</div></article>
    <article><span className="educator-icon educator-icon--yellow"><FileUp size={19} /></span><p className="eyebrow">LEARNING MATERIALS</p><h2>Upload PDF</h2><p>Text extraction and indexing use local server storage.</p><form onSubmit={upload}><label>Class <select value={grade} onChange={(event) => setGrade(event.target.value)}>{[1,2,3,4,5].map((n) => <option key={n} value={n}>Class {n}</option>)}</select></label><label>PDF file <input type="file" accept="application/pdf,.pdf" onChange={(event) => setFile(event.target.files?.[0] ?? null)} /></label><button className="button button--primary" disabled={busy}><FileUp size={15} /> {busy ? 'Working…' : 'Upload PDF'}</button></form></article>
    <article><span className="educator-icon educator-icon--lavender"><ChartNoAxesCombined size={19} /></span><p className="eyebrow">LEARNING INSIGHTS</p><h2>Progress</h2><p>Quiz and lesson records are stored per student. Class roster links are not yet part of this prototype.</p><div className="educator-empty"><ClipboardList size={19} /> {overview?.linked_students ? 'Roster available' : 'No class linked'}</div></article></div>
    <section className="translator-card"><h2>Your uploaded documents</h2>{documents.length ? documents.map((doc) => <div className="history-item" key={doc.id}><strong>{doc.filename}</strong> · Class {doc.grade} · {doc.page_count} pages · {doc.status}{doc.approved ? ' · approved' : ''}{doc.status === 'uploaded' && <button className="text-link" disabled={busy} onClick={() => indexDocument(doc.id)}>Build index</button>}</div>) : <p>No PDFs uploaded yet. Scanned image-only PDFs are not supported.</p>}</section>
  </div>
}
