import { AudioLines, BookOpen, Lightbulb, MessageCircle, Send, Sparkles } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { LockedFeature, PageHeading, StatusNote } from '../components/PageBits.jsx'
import { SpeechInput, SpeechOutput } from '../components/SpeechControls.jsx'
import { apiRequest } from '../services/api.js'

const examples = ['Why does the moon change shape?', 'Can you explain fractions?', 'What do plants need to grow?']

function languageName(code) {
  try { return new Intl.DisplayNames(['en'], { type: 'language' }).of(code) || code } catch { return code }
}

export default function TutorPage() {
  const [question, setQuestion] = useState('')
  const [language, setLanguage] = useState('en')
  const [notice, setNotice] = useState('')
  const [messages, setMessages] = useState([])
  const [conversationId, setConversationId] = useState(null)
  const [conversations, setConversations] = useState([])
  const [loading, setLoading] = useState(false)
  const [useTextbook, setUseTextbook] = useState(false)
  const [modelStatus, setModelStatus] = useState(null)
  const [voiceMode, setVoiceMode] = useState(true)
  const [voiceLanguage, setVoiceLanguage] = useState('auto')
  const [voiceSessionActive, setVoiceSessionActive] = useState(false)
  const [tutorSpeaking, setTutorSpeaking] = useState(false)
  const [pendingVoiceQuestion, setPendingVoiceQuestion] = useState(null)

  useEffect(() => {
    apiRequest('/conversations').then(setConversations).catch(() => setConversations([]))
    apiRequest('/tutor/status').then(setModelStatus).catch(() => setModelStatus({ ready: false, message: 'Could not check the Ollama connection.' }))
  }, [])

  async function submitQuestion(promptValue, replyLanguage = language, fromVoice = false) {
    if (!promptValue.trim()) { setNotice('I could not hear a question. Please try speaking again.'); return }
    setLoading(true)
    setNotice(fromVoice ? `Heard ${languageName(replyLanguage)}. Asking your tutor…` : '')
    try {
      const prompt = promptValue.trim()
      const result = await apiRequest('/tutor/ask', { method: 'POST', body: JSON.stringify({ message: prompt, language: replyLanguage, use_textbook: useTextbook, conversation_id: conversationId }) })
      setConversationId(result.conversation_id)
      setMessages((previous) => [...previous, { role: 'user', content: prompt, language: replyLanguage, spoken: fromVoice }, { role: 'assistant', content: result.reply, language: result.language, autoSpeak: voiceMode && fromVoice, sources: result.sources, recommendation: result.recommendation }])
      setConversations((previous) => [{ id: result.conversation_id, title: prompt }, ...previous.filter((item) => item.id !== result.conversation_id)])
      setQuestion('')
      setNotice('')
    } catch (error) {
      setNotice(error.message)
    } finally {
      setLoading(false)
    }
  }

  async function handleSubmit(event) {
    event.preventDefault()
    if (voiceMode) return
    await submitQuestion(question, language, false)
  }

  async function openConversation(id) {
    try {
      const result = await apiRequest(`/conversations/${id}`)
      setConversationId(result.id)
      setMessages(result.messages)
      setNotice('')
    } catch (error) {
      setNotice(error.message)
    }
  }

  return (
    <div className="page-stack">
      <PageHeading eyebrow="ASK · EXPLORE · UNDERSTAND" title="Your learning companion" description={voiceMode ? 'Speak your question and hear the tutor reply aloud.' : 'Type your question and read the tutor reply.'} action={<div className="tutor-actions"><label className="language-pill">I will speak <select aria-label="Speech recognition language" value={voiceLanguage} onChange={(event) => { const selected = event.target.value; setVoiceLanguage(selected); if (selected !== 'auto') setLanguage(selected) }}><option value="auto">Detect automatically</option><option value="en">English</option><option value="hi">हिन्दी</option><option value="te">తెలుగు</option></select></label><label className="language-pill">Reply in <select aria-label="Tutor response language" value={language} onChange={(event) => setLanguage(event.target.value)}>{!['en', 'te'].includes(language) && <option value={language}>{languageName(language)} · detected</option>}<option value="en">English</option><option value="hi">हिन्दी</option><option value="te">తెలుగు</option></select></label></div>} />
      <div className="tutor-layout">
        <section className="chat-panel">
          <div className="chat-panel__top"><div className="tutor-avatar"><Sparkles size={19} /></div><div><strong>Your tutor</strong><span><i /> {modelStatus?.ready ? 'Ollama model ready' : modelStatus ? 'Ollama unavailable' : 'Checking Ollama…'}</span></div><div className="interaction-mode" role="group" aria-label="Choose how to talk to the tutor"><button className={voiceMode ? 'interaction-mode__button is-active' : 'interaction-mode__button'} type="button" aria-pressed={voiceMode} onClick={() => { setVoiceMode(true); setPendingVoiceQuestion(null) }}><AudioLines size={16} /> Voice</button><button className={!voiceMode ? 'interaction-mode__button is-active' : 'interaction-mode__button'} type="button" aria-pressed={!voiceMode} onClick={() => { setVoiceMode(false); setVoiceSessionActive(false); setPendingVoiceQuestion(null) }}><MessageCircle size={16} /> Chat</button></div><span className="sample-label">LANGGRAPH</span></div>
          {messages.length ? <div className="chat-messages">{messages.map((message, index) => <article className={`chat-message chat-message--${message.role}`} key={`${index}-${message.role}`}><span>{message.role === 'user' ? 'YOU' : 'TUTOR'}</span>{message.role === 'user' && message.spoken && voiceMode ? <p className="spoken-question-label"><AudioLines size={16} /> Voice question · {languageName(message.language)}</p> : message.role === 'assistant' && message.autoSpeak && voiceMode ? <details className="spoken-answer-details"><summary><AudioLines size={16} /> Spoken answer · {languageName(message.language)}</summary><p>{message.content}</p></details> : <p>{message.content}</p>}{message.sources?.length > 0 && <div className="message-sources"><strong>Textbook references</strong>{message.sources.map((source) => <span key={`${source.document_id}-${source.page}`}>{source.filename}, page {source.page}</span>)}</div>}{message.recommendation && <small className="message-recommendation">{message.recommendation}</small>}{message.role === 'assistant' && <SpeechOutput text={message.content} language={message.language ?? language} autoPlay={message.autoSpeak} onPlaybackChange={setTutorSpeaking} />}</article>)}</div> : <div className="chat-empty"><div className="chat-welcome-icon"><MessageCircle size={24} /></div><h2>What are you curious about?</h2><p>Ask by voice in your language. Your tutor will speak the answer back.</p>{!voiceMode && <div className="suggestion-list">{examples.map((example) => <button type="button" key={example} onClick={() => { setQuestion(example); setNotice('') }}>{example}<span>↗</span></button>)}</div>}</div>}
          <form className="chat-composer" onSubmit={handleSubmit}>{!voiceMode && <textarea aria-label="Question text" placeholder="Type your question…" rows={3} value={question} onChange={(event) => { setQuestion(event.target.value); setNotice('') }} onKeyDown={(event) => { if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) { event.preventDefault(); event.currentTarget.form?.requestSubmit() } }} disabled={loading} />}<div className="composer-tools"><div className="composer-actions"><SpeechInput languageHint={voiceLanguage} disabled={loading || tutorSpeaking} autoSubmit={voiceMode} continuousMode={voiceMode} sessionActive={voiceSessionActive} onSessionChange={setVoiceSessionActive} onTranscript={(transcript, detectedLanguage, probability, source) => { const cleanTranscript = transcript.slice(0, 2000); const replyLanguage = voiceLanguage === 'auto' ? detectedLanguage : voiceLanguage; setQuestion(cleanTranscript); setLanguage(replyLanguage); if (voiceMode && voiceLanguage === 'auto' && source === 'model' && typeof probability === 'number' && probability < 0.55) { setPendingVoiceQuestion({ text: cleanTranscript, language: replyLanguage, canSend: true }); setNotice(`I’m not confident whether I heard ${languageName(replyLanguage)} correctly. Check the transcript below before I send it.`); return false } if (voiceMode) { setPendingVoiceQuestion(null); void submitQuestion(cleanTranscript, replyLanguage, true); return true } setNotice(`Speech language: ${languageName(replyLanguage)}. Check your question, then send.`); return false }} /><label className="retrieval-toggle"><input type="checkbox" checked={useTextbook} onChange={(event) => setUseTextbook(event.target.checked)} /> Look in approved textbooks</label></div>{voiceMode ? <p className="voice-mode-hint"><AudioLines size={14} />{voiceSessionActive ? 'Listening for your next question. Pause when you finish speaking.' : 'Start a voice conversation. It will listen, send your question after a pause, and listen again after the reply.'}</p> : <button className="send-button send-button--labeled" type="submit" disabled={loading}><Send size={16} />{loading ? 'Thinking…' : 'Send question'}</button>}</div>{voiceMode && pendingVoiceQuestion && <div className="voice-transcript-review" role="group" aria-label="Review recognized speech"><strong>Let’s check what I heard</strong><p>{pendingVoiceQuestion.text || 'No clear words were recognized.'}</p>{pendingVoiceQuestion.canSend && <button className="button button--primary" type="button" disabled={loading} onClick={() => { const pending = pendingVoiceQuestion; setPendingVoiceQuestion(null); void submitQuestion(pending.text, pending.language, true) }}>Yes, ask this</button>}</div>}</form>
          {notice && <StatusNote tone="warm">{notice}</StatusNote>}
          <p className="chat-disclaimer">Your recording is sent to this backend for transcription. The detected language is used for the tutor reply. Check the transcript before sending.</p>
        </section>
        <aside className="tutor-side"><div className="tutor-side-card"><span className="side-card-icon"><Lightbulb size={18} /></span><p className="eyebrow">A HELPFUL HINT</p><h3>There’s no such thing as a silly question.</h3><p>Try asking for a simpler explanation or a real-world example.</p></div><div className="tutor-side-card tutor-side-card--soft"><p className="eyebrow">LEARNING TOGETHER</p><div className="tip-row"><BookOpen size={17} /><span>Start with what you already know.</span></div><Link className="text-link" to="/learn">Explore lessons <span>→</span></Link></div>
          <div className="tutor-side-card"><p className="eyebrow">YOUR CONVERSATIONS</p>{conversations.length ? <div className="history-list">{conversations.slice(0, 8).map((item) => <button key={item.id} type="button" className={item.id === conversationId ? 'history-item history-item--active' : 'history-item'} onClick={() => openConversation(item.id)}>{item.title}</button>)}</div> : <p className="history-empty">Conversations appear here after a model response is saved.</p>}<button className="text-link history-new" type="button" onClick={() => { setConversationId(null); setMessages([]); setQuestion(''); setNotice('') }}>Start a new conversation +</button></div>
          {!modelStatus?.ready && <LockedFeature title={modelStatus?.connected ? 'Configured model not found' : 'Start Ollama to use the tutor'} description={modelStatus?.message ?? 'Checking the local Ollama service…'} />}
        </aside>
      </div>
    </div>
  )
}
