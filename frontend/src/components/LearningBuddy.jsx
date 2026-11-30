import { useState } from 'react'

/** A small original SVG learning companion with an accessible tap interaction. */
export default function LearningBuddy({ size = 'large' }) {
  const [showMessage, setShowMessage] = useState(false)

  return (
    <div className={`learning-buddy learning-buddy--${size}`}>
      <button
        className="learning-buddy__button"
        type="button"
        aria-label="Ask the learning buddy for a cheerful message"
        aria-expanded={showMessage}
        onClick={() => setShowMessage((shown) => !shown)}
      >
        <svg viewBox="0 0 150 150" aria-hidden="true" focusable="false">
          <ellipse cx="76" cy="137" rx="43" ry="7" fill="#41654c" opacity=".14" />
          <path className="buddy-wing buddy-wing--left" d="M39 75c-19 2-25 20-18 37 8 16 24 17 37 6z" fill="#c77c50" />
          <path className="buddy-wing buddy-wing--right" d="M111 75c19 2 25 20 18 37-8 16-24 17-37 6z" fill="#c77c50" />
          <path d="M42 60c2-23 16-38 34-38s32 15 34 38l-5 58c-2 14-15 22-29 22s-27-8-29-22z" fill="#dd9a60" />
          <path d="M43 49 36 26l24 13M107 49l7-23-24 13" fill="#c77c50" stroke="#b96f4c" strokeWidth="3" strokeLinejoin="round" />
          <path d="M48 67c0-14 10-24 22-24 8 0 13 5 16 12 3-7 8-12 16-12 12 0 22 10 22 24s-10 25-22 25c-8 0-14-5-17-12-3 7-9 12-17 12-12 0-20-11-20-25" fill="#fff8e9" />
          <circle cx="68" cy="67" r="8" fill="#334d3c" /><circle cx="98" cy="67" r="8" fill="#334d3c" />
          <circle cx="70" cy="64" r="2.5" fill="#fff" /><circle cx="100" cy="64" r="2.5" fill="#fff" />
          <path d="m79 78 7 8 7-8z" fill="#e58e55" />
          <path d="M58 107c9-8 27-9 37 0v27H58z" fill="#f4d77f" />
          <path d="M76 111h2v19h-2" stroke="#c89c4b" strokeWidth="2" />
          <path d="M64 118c4 3 8 3 12 0M80 118c4 3 8 3 12 0" fill="none" stroke="#c89c4b" strokeWidth="2" strokeLinecap="round" />
          <path className="buddy-star buddy-star--one" d="m27 54 3 7 7 3-7 3-3 7-3-7-7-3 7-3z" fill="#f2c961" />
          <path className="buddy-star buddy-star--two" d="m127 40 2 5 5 2-5 2-2 5-2-5-5-2 5-2z" fill="#84a77b" />
          <path d="M66 137v6m22-6v6" stroke="#9c6548" strokeWidth="4" strokeLinecap="round" />
        </svg>
      </button>
      {showMessage && <span className="learning-buddy__message" role="status">Tap a subject and let’s explore!</span>}
    </div>
  )
}
