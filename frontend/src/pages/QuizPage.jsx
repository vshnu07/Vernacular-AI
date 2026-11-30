import { ArrowRight, Check, CircleHelp, RotateCcw, Sparkles, X } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { PageHeading, StatusNote } from '../components/PageBits.jsx'
import { apiRequest } from '../services/api.js'

export default function QuizPage() {
  const [quizzes, setQuizzes] = useState([])
  const [quiz, setQuiz] = useState(null)
  const [answers, setAnswers] = useState({})
  const [result, setResult] = useState(null)
  const [notice, setNotice] = useState('')
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  useEffect(() => { apiRequest('/quizzes').then((items) => { setQuizzes(items); setQuiz(items[0] ?? null); if (!items.length) setNotice('No active quiz is available yet.') }).catch((error) => setNotice(error.message)).finally(() => setLoading(false)) }, [])
  function chooseQuiz(id) {
    setQuiz(quizzes.find((item) => item.id === Number(id)) ?? null)
    setAnswers({})
    setResult(null)
    setNotice('')
  }
  async function submitQuiz(event) {
    event.preventDefault()
    if (!quiz || Object.keys(answers).length !== quiz.questions.length) { setNotice('Choose one answer for every question before checking your work.'); return }
    setSubmitting(true); setNotice('')
    try { setResult(await apiRequest(`/quizzes/${quiz.id}/attempts`, { method: 'POST', body: JSON.stringify({ answers: quiz.questions.map((_, index) => answers[index]) }) })) }
    catch (error) { setNotice(error.message) }
    finally { setSubmitting(false) }
  }
  function reset() { setAnswers({}); setResult(null); setNotice('') }
  return <div className="page-stack"><PageHeading eyebrow="A LITTLE PRACTICE" title={quiz?.title ?? 'Practice quiz'} description="Choose a subject, answer each question, then review your score and explanations." action={quiz && <div className="quiz-picker"><label htmlFor="quiz-choice">Quiz</label><select id="quiz-choice" value={quiz.id} onChange={(event) => chooseQuiz(event.target.value)}>{quizzes.map((item) => <option value={item.id} key={item.id}>{item.title}</option>)}</select><span className="quiz-level">{quiz.difficulty.toUpperCase()} · {quiz.questions.length} QUESTIONS</span></div>} />
    {loading && <p>Loading quiz…</p>}{notice && <StatusNote tone="warm">{notice}</StatusNote>}
    {result && <div className="quiz-result"><span className="result-spark"><Sparkles size={19} /></span><div><p className="eyebrow">YOUR SAVED RESULT</p><h2>{result.correct_count} out of {result.total_questions} correct · {result.score}%</h2><p>Your score was saved and contributes to your learning progress.</p></div><button type="button" className="button button--quiet" onClick={reset}><RotateCcw size={15} /> Try again</button></div>}
    {quiz && <form className="quiz-form" onSubmit={submitQuiz}>{quiz.questions.map((question, index) => <fieldset className="question-card" key={`${quiz.id}-${index}`}><legend><span className="question-number">{String(index + 1).padStart(2, '0')}</span><span>{question.prompt}</span></legend><div className="answer-options">{question.options.map((option, optionIndex) => { const picked = answers[index] === optionIndex; const correct = result && picked && result.correct_answers[index];
          const wrong = result && picked && !result.correct_answers[index]; return <label className={`answer-option${picked ? ' answer-option--picked' : ''}${correct ? ' answer-option--correct' : ''}${wrong ? ' answer-option--wrong' : ''}`} key={option}><input type="radio" name={`q-${index}`} checked={picked} disabled={!!result} onChange={() => setAnswers({ ...answers, [index]: optionIndex })} /><span className="answer-letter">{String.fromCharCode(65 + optionIndex)}</span><span>{option}</span>{correct && <Check size={16} />}{wrong && <X size={16} />}</label> })}</div>{result && <div className="answer-explanation"><CircleHelp size={15} /> {result.explanations[index]}</div>}</fieldset>)}
      {!result && <div className="quiz-submit-row"><p>Take your time. Your attempt is saved to your profile.</p><button type="submit" className="button button--primary" disabled={submitting}>{submitting ? 'Saving…' : 'Check my answers'} <ArrowRight size={16} /></button></div>}</form>}
    <div className="learning-note"><Sparkles size={18} /><p><strong>Practice for learning</strong><br />Quiz scores are stored with your account and used for transparent topic progress.</p><Link className="text-link" to="/learn">Explore lessons</Link></div>
  </div>
}
