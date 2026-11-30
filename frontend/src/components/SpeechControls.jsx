import { Mic2, Square, Volume2 } from 'lucide-react'
import { useCallback, useEffect, useRef, useState } from 'react'
import { apiRequest, getToken } from '../services/api.js'

// Submit a continuous voice turn after 750 ms of silence.
const SILENCE_TO_SUBMIT_MS = 750
const BROWSER_SPEECH_RATE = 1.12

function languageLabel(code) {
  try {
    return new Intl.DisplayNames(['en'], { type: 'language' }).of(code) || code
  } catch {
    return code
  }
}

function removeEmoji(text) {
  return text
    .replace(/[\p{Extended_Pictographic}\uFE0F\u{1F1E6}-\u{1F1FF}]/gu, '')
    .replace(/\u200D/gu, '')
    .replace(/\s{2,}/g, ' ')
    .trim()
}

export function SpeechInput({ onTranscript, languageHint = 'auto', autoSubmit = false, disabled = false, continuousMode = false, sessionActive = false, onSessionChange }) {
  const [recording, setRecording] = useState(false)
  const [processing, setProcessing] = useState(false)
  const [message, setMessage] = useState('')
  const [lastLanguage, setLastLanguage] = useState(null)
  const [hasRecording, setHasRecording] = useState(false)
  const recorderRef = useRef(null)
  const streamRef = useRef(null)
  const chunksRef = useRef([])
  const lastAudioRef = useRef(null)
  const timeoutRef = useRef(null)
  const silenceTimerRef = useRef(null)
  const audioContextRef = useRef(null)
  const startRecordingRef = useRef(null)

  useEffect(() => () => {
    window.clearTimeout(timeoutRef.current)
    window.clearInterval(silenceTimerRef.current)
    audioContextRef.current?.close()
    if (recorderRef.current?.state === 'recording') {
      recorderRef.current.onstop = null
      recorderRef.current.stop()
    }
    streamRef.current?.getTracks().forEach((track) => track.stop())
  }, [])

  useEffect(() => {
    if (!continuousMode && sessionActive && recorderRef.current?.state === 'recording') {
      recorderRef.current.stop()
    }
  }, [continuousMode, sessionActive])

  useEffect(() => {
    if (!continuousMode || !sessionActive || disabled || processing || recording) return undefined
    const timer = window.setTimeout(() => startRecordingRef.current?.(true), 250)
    return () => window.clearTimeout(timer)
  }, [continuousMode, disabled, processing, recording, sessionActive])

  async function transcribeAudio(audio, languageHint = null) {
    const form = new FormData()
    form.append('file', audio, 'voice-question.webm')
    if (languageHint) form.append('language_hint', languageHint)
    setProcessing(true)
    setMessage(languageHint ? `Recognizing speech as ${languageLabel(languageHint)}…` : 'Listening to your question and checking its language…')
    try {
      const result = await apiRequest('/speech/transcribe', { method: 'POST', body: form })
      setLastLanguage(result.language)
      const accepted = onTranscript(result.transcript, result.language, result.language_probability, result.language_source)
      setMessage(autoSubmit && accepted !== false
        ? `I heard ${languageLabel(result.language)}. Your tutor is preparing a spoken answer…`
        : autoSubmit
          ? `I heard ${languageLabel(result.language)}. Check the language selection and try again.`
          : `I heard ${languageLabel(result.language)}. Check your question, then send it.`)
      return accepted
    } catch (error) {
      setMessage(error.message || 'I could not understand that recording. Please try again.')
    } finally {
      setProcessing(false)
    }
  }

  function retryAsTelugu() {
    if (lastAudioRef.current && !processing) transcribeAudio(lastAudioRef.current, 'te')
  }

  async function startRecording(isContinuous = false) {
    if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
      setMessage('This browser cannot record audio. Try a recent version of Chrome, Edge, or Safari.')
      return
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      streamRef.current = stream
      chunksRef.current = []
      lastAudioRef.current = null
      setHasRecording(false)
      setLastLanguage(null)
      const mimeType = typeof MediaRecorder.isTypeSupported === 'function'
        ? ['audio/webm;codecs=opus', 'audio/mp4', 'audio/webm'].find((type) => MediaRecorder.isTypeSupported(type))
        : undefined
      const recorder = new MediaRecorder(stream, mimeType ? { mimeType } : undefined)
      recorderRef.current = recorder
      recorder.ondataavailable = (event) => {
        if (event.data.size) chunksRef.current.push(event.data)
      }
      recorder.onstop = async () => {
        setRecording(false)
        window.clearTimeout(timeoutRef.current)
        window.clearInterval(silenceTimerRef.current)
        audioContextRef.current?.close()
        audioContextRef.current = null
        stream.getTracks().forEach((track) => track.stop())
        streamRef.current = null
        const audio = new Blob(chunksRef.current, { type: recorder.mimeType || 'audio/webm' })
        if (!audio.size) {
          setMessage('No audio was recorded. Tap the microphone and try again.')
          return
        }
        if (audio.size > 10_000_000) {
          setMessage('That recording is too long to send. Please keep it under 90 seconds and try again.')
          return
        }
        lastAudioRef.current = audio
        setHasRecording(true)
        setLastLanguage(null)
        const accepted = await transcribeAudio(audio, languageHint === 'auto' ? null : languageHint)
        if (continuousMode && accepted === false) {
          onSessionChange?.(false)
        }
      }
      if (continuousMode && isContinuous) {
        const AudioContextClass = window.AudioContext || window.webkitAudioContext
        if (AudioContextClass) {
          try {
            const context = new AudioContextClass()
            await context.resume()
            const analyser = context.createAnalyser()
            analyser.fftSize = 512
            context.createMediaStreamSource(stream).connect(analyser)
            audioContextRef.current = context
            const samples = new Uint8Array(analyser.fftSize)
            let speechStarted = false
            let quietSince = null
            silenceTimerRef.current = window.setInterval(() => {
              analyser.getByteTimeDomainData(samples)
              let energy = 0
              for (const sample of samples) {
                const normalized = (sample - 128) / 128
                energy += normalized * normalized
              }
              const rms = Math.sqrt(energy / samples.length)
              if (rms > 0.015) {
                speechStarted = true
                quietSince = null
              } else if (speechStarted) {
                quietSince ??= Date.now()
                if (Date.now() - quietSince > SILENCE_TO_SUBMIT_MS && recorder.state === 'recording') {
                  recorder.stop()
                  setRecording(false)
                }
              }
            }, 120)
          } catch {
            setMessage('Automatic pause detection is unavailable here. Tap Stop conversation when you are done.')
          }
        }
      }
      recorder.start()
      setRecording(true)
      setMessage(continuousMode ? 'Listening. Pause when you finish speaking.' : 'Listening… Tap the microphone again when you finish speaking.')
      timeoutRef.current = window.setTimeout(() => {
        if (recorder.state === 'recording') recorder.stop()
        setRecording(false)
      }, 90_000)
    } catch (error) {
      streamRef.current?.getTracks().forEach((track) => track.stop())
      streamRef.current = null
      const denied = error.name === 'NotAllowedError' || error.name === 'PermissionDeniedError'
      setMessage(denied ? 'Microphone permission was denied. Allow it in your browser settings, then try again.' : 'The microphone could not start. Check that it is connected and try again.')
    }
  }

  useEffect(() => {
    startRecordingRef.current = startRecording
  })

  function toggleRecording() {
    if (continuousMode) {
      if (sessionActive) {
        onSessionChange?.(false)
        if (recorderRef.current?.state === 'recording') recorderRef.current.stop()
        setRecording(false)
      } else {
        onSessionChange?.(true)
        setMessage('Starting voice conversation…')
      }
      return
    }
    if (recording) {
      recorderRef.current?.stop()
      setRecording(false)
    } else if (!processing) {
      startRecording()
    }
  }

  return (
    <div className="speech-control speech-input-control">
      <button type="button" className={`voice-input-button${recording ? ' is-listening' : ''}`} onClick={toggleRecording} disabled={continuousMode ? !sessionActive && (processing || disabled) : processing || disabled} aria-label={continuousMode ? sessionActive ? 'Stop voice conversation' : 'Start voice conversation' : recording ? 'Stop recording your question' : 'Record your question'}>
        {recording ? <Square size={17} /> : <Mic2 size={19} />}
        <span>{continuousMode ? sessionActive ? 'Stop conversation' : 'Start voice conversation' : recording ? 'Finish speaking' : processing ? 'Recognizing…' : autoSubmit ? 'Speak your question' : 'Ask by voice'}</span>
      </button>
      {hasRecording && lastLanguage && lastLanguage !== 'te' && <button type="button" className="language-retry-button" onClick={retryAsTelugu} disabled={processing}>Spoke Telugu? Try Telugu</button>}
      {message && <span role="status" aria-live="polite">{message}</span>}
    </div>
  )
}

export function SpeechOutput({ text, language = 'en', autoPlay = false, onPlaybackChange }) {
  const [message, setMessage] = useState('')
  const [speaking, setSpeaking] = useState(false)
  const attemptedAutoPlay = useRef(false)
  const spokenText = removeEmoji(text)

  useEffect(() => () => window.speechSynthesis?.cancel(), [])

  const speakInBrowser = useCallback((fallbackMessage = '') => {
    if (!spokenText) {
      setMessage('There is no spoken text in this answer.')
      return
    }
    if (!('speechSynthesis' in window)) {
      setMessage('Audio playback is not available in this browser.')
      return
    }
    const voices = window.speechSynthesis.getVoices()
    const voice = voices.find((item) => item.lang.toLowerCase().startsWith(language.toLowerCase()))
    if (!voice) {
      onPlaybackChange?.(false)
      setSpeaking(false)
      setMessage(`${fallbackMessage ? `${fallbackMessage} ` : ''}This device has no installed ${languageLabel(language)} speaking voice. The answer is available as text.`)
      return
    }
    window.speechSynthesis.cancel()
    const utterance = new SpeechSynthesisUtterance(spokenText)
    utterance.rate = BROWSER_SPEECH_RATE
    utterance.lang = voice.lang
    utterance.voice = voice
    utterance.onend = () => { setSpeaking(false); onPlaybackChange?.(false) }
    utterance.onerror = () => { setSpeaking(false); onPlaybackChange?.(false); setMessage('Audio playback could not start. The answer is available as text.') }
    setSpeaking(true)
    onPlaybackChange?.(true)
    setMessage(`Using this device’s ${languageLabel(language)} voice.`)
    window.speechSynthesis.speak(utterance)
  }, [language, onPlaybackChange, spokenText])

  const speak = useCallback(async () => {
    if (!spokenText) {
      setMessage('There is no spoken text in this answer.')
      return
    }
    if (getToken()) {
      setMessage('Preparing audio…')
      setSpeaking(true)
      onPlaybackChange?.(true)
      let url
      try {
        const result = await apiRequest('/speech/synthesize', { method: 'POST', body: JSON.stringify({ text: spokenText, language }) })
        const raw = window.atob(result.audio_base64)
        const bytes = Uint8Array.from(raw, (character) => character.charCodeAt(0))
        url = URL.createObjectURL(new Blob([bytes], { type: result.mime_type }))
        const audio = new Audio(url)
        audio.onended = () => { setSpeaking(false); onPlaybackChange?.(false); URL.revokeObjectURL(url) }
        audio.onerror = () => { setSpeaking(false); onPlaybackChange?.(false); URL.revokeObjectURL(url); speakInBrowser('The configured speech service did not play audio.') }
        setSpeaking(true)
        setMessage('Playing generated audio.')
        await audio.play()
      } catch (error) {
        if (url) URL.revokeObjectURL(url)
        setSpeaking(false)
        onPlaybackChange?.(false)
        speakInBrowser(error.message)
      }
      return
    }
    speakInBrowser()
  }, [language, onPlaybackChange, speakInBrowser, spokenText])

  useEffect(() => {
    if (autoPlay && !attemptedAutoPlay.current) {
      attemptedAutoPlay.current = true
      speak()
    }
  }, [autoPlay, speak])

  return <div className="speech-control"><button type="button" className="icon-button" onClick={speak} aria-label={`Play answer aloud in ${languageLabel(language)}`} title="Play answer aloud"><Volume2 size={17} /></button>{message && <span role="status">{message}</span>}{speaking && <span role="status">Playing audio…</span>}</div>
}
