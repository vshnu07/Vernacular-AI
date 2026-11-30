import { ArrowDownUp, Clipboard, Languages } from 'lucide-react'
import { useState } from 'react'
import { PageHeading, StatusNote } from '../components/PageBits.jsx'
import { SpeechInput, SpeechOutput } from '../components/SpeechControls.jsx'
import { apiRequest } from '../services/api.js'
import { useEffect } from 'react'

export default function TranslatePage() {
  const [reverse, setReverse] = useState(false)
  const [source, setSource] = useState('')
  const [notice, setNotice] = useState('')
  const [translation, setTranslation] = useState(null)
  const [history, setHistory] = useState([])
  const [loading, setLoading] = useState(false)
  const from = reverse ? 'తెలుగు' : 'English'
  const to = reverse ? 'English' : 'తెలుగు'

  useEffect(() => { apiRequest('/translations/history').then(setHistory).catch(() => {}) }, [])

  async function handleSubmit(event) {
    event.preventDefault()
    if (!source.trim()) { setNotice('Enter a word or sentence to prepare it for translation.'); return }
    setNotice('')
    setLoading(true)
    try {
      const result = await apiRequest('/translations', { method: 'POST', body: JSON.stringify({ text: source.trim(), source_language: reverse ? 'te' : 'en', target_language: reverse ? 'en' : 'te' }) })
      setTranslation(result)
      setHistory((items) => [result, ...items.filter((item) => item.id !== result.id)].slice(0, 10))
    } catch (error) {
      setTranslation(null)
      setNotice(error.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="page-stack">
      <PageHeading eyebrow="WORDS THAT BRING US CLOSER" title="Translation space" description="Translate text between English and Telugu. Your local Ollama model is used when BHASHINI is not configured." />
      <section className="translator-card">
        <div className="translator-language-row"><div className="translator-language"><span className="language-dot">A</span><span><small>FROM</small><strong>{from}</strong></span></div><button className="swap-button" type="button" onClick={() => { setReverse(!reverse); setNotice(''); setTranslation(null) }} aria-label="Swap source and target languages"><ArrowDownUp size={18} /></button><div className="translator-language"><span className="language-dot language-dot--telugu">అ</span><span><small>TO</small><strong>{to}</strong></span></div></div>
        <form onSubmit={handleSubmit}><label className="sr-only" htmlFor="translation-source">Text to translate</label><textarea id="translation-source" value={source} onChange={(event) => { setSource(event.target.value); setNotice(''); setTranslation(null) }} maxLength={1000} placeholder={`Type a word or sentence in ${from}…`} rows={5} /><div className="translator-footer"><span>{source.length}/1000 characters</span><div><SpeechInput language={reverse ? 'te' : 'en'} onTranscript={(transcript) => { setSource(transcript.slice(0, 1000)); setNotice('') }} /><button className="button button--primary" type="submit" disabled={loading}><Languages size={16} /> {loading ? 'Translating…' : 'Translate'}</button></div></div></form>
        {notice && <StatusNote tone="warm">{notice}</StatusNote>}
        <div className="translation-output"><div className="output-label"><span>TRANSLATION</span><span>{translation?.provider ?? 'Ready to translate'}</span></div><div className="output-placeholder">{translation?.translated_text ?? 'Your translated text will appear here.'}</div><div className="output-tools"><button type="button" disabled={!translation} onClick={() => navigator.clipboard?.writeText(translation.translated_text).then(() => setNotice('Translation copied to clipboard.'))}><Clipboard size={15} /> Copy</button>{translation && <SpeechOutput text={translation.translated_text} language={reverse ? 'en' : 'te'} />}</div></div>
      </section>
      {history.length > 0 && <section className="translator-card"><h2>Recent translations</h2><div className="history-list">{history.slice(0, 5).map((item) => <button className="history-item" type="button" key={item.id} onClick={() => { setSource(item.source_text); setTranslation(item); setReverse(item.source_language === 'te') }}><strong>{item.source_text}</strong><span>{item.translated_text}</span></button>)}</div></section>}
      <div className="translation-notes"><div><span>01</span><p><strong>Text translation</strong><br />Enter text in English or Telugu.</p></div><div><span>02</span><p><strong>Language direction</strong><br />Use the arrow to switch directions.</p></div><div><span>03</span><p><strong>Quality first</strong><br />We’ll evaluate translations before enabling them.</p></div></div>
    </div>
  )
}
