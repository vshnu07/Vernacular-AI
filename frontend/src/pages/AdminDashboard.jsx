import { useEffect, useState } from 'react'
import { Activity, BookOpen, CheckCircle2, Clock3, Languages, RefreshCw, Settings2, Shield, UserCheck, Users, UserX } from 'lucide-react'
import { PageHeading, StatusNote } from '../components/PageBits.jsx'
import { apiRequest } from '../services/api.js'
import WorkspaceIllustration from '../components/WorkspaceIllustration.jsx'

export default function AdminDashboard() {
  const [overview, setOverview] = useState(null)
  const [metrics, setMetrics] = useState(null)
  const [documents, setDocuments] = useState([])
  const [classrooms, setClassrooms] = useState([])
  const [users, setUsers] = useState([])
  const [activity, setActivity] = useState([])
  const [notice, setNotice] = useState('')
  const [busy, setBusy] = useState(false)

  async function refresh() {
    const [overviewData, metricData, documentData, classroomData, userData, activityData] = await Promise.all([
      apiRequest('/admin/overview'), apiRequest('/admin/metrics'), apiRequest('/documents'),
      apiRequest('/admin/classrooms'), apiRequest('/admin/users'), apiRequest('/admin/activity'),
    ])
    setOverview(overviewData)
    setMetrics(metricData)
    setDocuments(documentData)
    setClassrooms(classroomData)
    setUsers(userData)
    setActivity(activityData)
  }

  useEffect(() => {
    let current = true
    Promise.all([
      apiRequest('/admin/overview'), apiRequest('/admin/metrics'), apiRequest('/documents'),
      apiRequest('/admin/classrooms'), apiRequest('/admin/users'), apiRequest('/admin/activity'),
    ]).then(([overviewData, metricData, documentData, classroomData, userData, activityData]) => {
      if (current) {
        setOverview(overviewData); setMetrics(metricData); setDocuments(documentData)
        setClassrooms(classroomData); setUsers(userData); setActivity(activityData)
      }
    }).catch((error) => { if (current) setNotice(error.message) })
    return () => { current = false }
  }, [])

  async function updateUserStatus(user) {
    setBusy(true); setNotice('')
    try {
      await apiRequest(`/admin/users/${user.id}/status`, { method: 'PATCH', body: JSON.stringify({ is_active: !user.is_active }) })
      await refresh()
      setNotice(`${user.name}'s account is now ${user.is_active ? 'inactive' : 'active'}.`)
    } catch (error) { setNotice(error.message) } finally { setBusy(false) }
  }

  async function approve(id) {
    setBusy(true); setNotice('')
    try { await apiRequest(`/documents/${id}/approve`, { method: 'POST' }); await refresh(); setNotice('Document approved for grade-matched tutor retrieval.') }
    catch (error) { setNotice(error.message) } finally { setBusy(false) }
  }

  return <div className="page-stack">
    <PageHeading eyebrow="ADMIN SPACE" title="Platform overview" description="Manage accounts, review learning materials, and monitor safe operational activity." action={<button className="button button--quiet" onClick={() => refresh().catch((error) => setNotice(error.message))}><RefreshCw size={15} /> Refresh</button>} />
    {notice && <StatusNote tone="warm">{notice}</StatusNote>}
    <div className="admin-notice"><Shield size={20} /><div><strong>{overview?.administrator ?? 'Administrator workspace'}</strong><p>{overview?.message ?? 'Loading administrator access…'}</p></div><WorkspaceIllustration kind="admin" /><Settings2 size={20} /></div>

    <div className="admin-grid">
      <article className="admin-card"><span className="educator-icon educator-icon--green"><Users size={19} /></span><h2>User accounts</h2><p>{metrics ? `${metrics.active_users} active of ${metrics.total_users} accounts · ${metrics.students} students · ${metrics.teachers} teachers` : 'Loading account totals…'}</p><a className="text-link" href="#admin-users">Manage accounts ↓</a></article>
      <article className="admin-card"><span className="educator-icon educator-icon--yellow"><BookOpen size={19} /></span><h2>Learning content</h2><p>{metrics ? `${metrics.pending_documents} indexed document${metrics.pending_documents === 1 ? '' : 's'} waiting for approval.` : 'Loading document review status…'}</p><a className="text-link" href="#admin-documents">Review documents ↓</a></article>
      <article className="admin-card"><span className="educator-icon educator-icon--lavender"><Languages size={19} /></span><h2>Language services</h2><p>English and Telugu are available in the app. Provider credentials stay in the server environment.</p><span className="feature-tag">Credential-gated</span></article>
      <article className="admin-card"><span className="educator-icon educator-icon--blue"><Activity size={19} /></span><h2>Agent activity</h2><p>{metrics ? `${metrics.agent_actions_30_days} logged actions in the last 30 days.` : 'Loading activity totals…'}</p><a className="text-link" href="#admin-activity">View activity ↓</a></article>
    </div>

    <section className="translator-card admin-section" id="admin-users"><h2>Account management</h2><p>Activate or deactivate student and teacher access. Administrator accounts are protected from changes here.</p>{users.length ? <div className="admin-user-list"><div className="admin-user-row admin-user-row--header"><span>ACCOUNT</span><span>ROLE</span><span>STATUS</span><span>ACTION</span></div>{users.map((user) => <div className="admin-user-row" key={user.id}><span className="admin-user-identity"><strong>{user.name}</strong><small>{user.email}</small></span><span className="role-tag">{user.role}</span><span className={user.is_active ? 'status-active' : 'status-inactive'}>{user.is_active ? 'Active' : 'Inactive'}</span><button className={`button button--small ${user.is_active ? 'button--quiet' : 'button--primary'}`} type="button" disabled={busy || user.role === 'admin'} onClick={() => updateUserStatus(user)}>{user.is_active ? <><UserX size={14} /> Deactivate</> : <><UserCheck size={14} /> Reactivate</>}</button></div>)}</div> : <p>No user accounts found.</p>}</section>

    <section className="translator-card admin-section"><h2>Classroom oversight</h2><p>Read-only progress summaries across teacher-created classrooms.</p>{classrooms.length ? <div className="admin-classroom-list">{classrooms.map((classroom) => <article className="admin-classroom" key={classroom.id}><div><strong>{classroom.name}</strong><span>Class {classroom.grade} · {classroom.students.length} students</span></div>{classroom.students.length ? classroom.students.map((student) => <p key={student.id}><span>{student.name}</span><span>{student.completed_topics} topics · {student.average_mastery}% mastery{student.latest_quiz_score === null ? '' : ` · quiz ${student.latest_quiz_score}%`}</span></p>) : <p>No students have joined this class yet.</p>}</article>)}</div> : <p>No teacher classrooms have been created yet.</p>}</section>

    <section className="translator-card admin-section" id="admin-documents"><h2>Document review queue</h2><p>Only indexed documents can be approved for tutor retrieval.</p>{documents.length ? documents.map((doc) => <div className="history-item" key={doc.id}><strong>{doc.filename}</strong> · Class {doc.grade} · {doc.page_count} pages · {doc.status}{doc.approved ? ' · approved' : ''}{doc.status === 'indexed' && !doc.approved && <button className="button button--primary" disabled={busy} onClick={() => approve(doc.id)}><CheckCircle2 size={15} /> Approve for retrieval</button>}</div>) : <p>No uploaded educational documents are waiting for review.</p>}</section>

    <section className="translator-card admin-section" id="admin-activity"><h2>Recent agent activity</h2><p>Operational metadata only; prompts and private model reasoning are not shown.</p>{activity.length ? <div className="admin-activity-list">{activity.map((item, index) => <div className="admin-activity-row" key={`${item.agent_name}-${item.created_at}-${index}`}><span className="activity-agent"><Activity size={14} /><strong>{item.agent_name}</strong></span><span>{item.action.replaceAll('_', ' ')}</span><span className={`activity-outcome activity-outcome--${item.outcome}`}>{item.outcome}</span><span><Clock3 size={13} /> {item.duration_ms} ms</span></div>)}</div> : <p>No agent activity has been recorded yet. Tutor requests will appear here.</p>}</section>
  </div>
}
