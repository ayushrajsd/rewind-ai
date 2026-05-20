import { useState } from 'react'
import { askQuestion } from '../api'

const NUDGES = [
  'Summarise today\'s class in 3 key points',
  'Explain a concept using the real-app example from class',
  'Walk me through the live demo step by step',
  'What are the most common mistakes to avoid?',
  'What\'s the difference between the two main concepts taught today?',
  'Give me a quick question to test if I understood',
]

export default function QueryPanel({ classes, selectedClass, onSelectClass }) {
  const [question, setQuestion] = useState('')
  const [loading, setLoading] = useState(false)
  const [answer, setAnswer] = useState(null)  // { text, sources } | null
  const [error, setError] = useState(null)
  const [showSources, setShowSources] = useState(false)

  const hasClasses = classes.length > 0

  const handleAsk = async (q) => {
    const query = (q || question).trim()
    if (!query || !selectedClass) return
    setLoading(true)
    setAnswer(null)
    setError(null)
    setShowSources(false)
    setQuestion(query)
    try {
      const res = await askQuestion(query, selectedClass)
      setAnswer({ text: res.answer, sources: res.sources || [] })
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleAsk() }
  }

  return (
    <div className="card">
      <div className="card-header">
        <div className="card-title">Ask about your class</div>
        <div className="card-subtitle">Get explanations grounded in what was actually taught</div>
      </div>

      <div className="card-body">
        {!hasClasses && (
          <div className="no-class-banner">
            ← Add a class script first to start asking questions
          </div>
        )}

        {/* Class selector */}
        {hasClasses && (
          <div className="class-selector">
            <div className="selector-label">Class</div>
            <select
              className="class-select"
              value={selectedClass || ''}
              onChange={(e) => onSelectClass(e.target.value)}
            >
              {classes.map((cls) => (
                <option key={cls} value={cls}>{cls}</option>
              ))}
            </select>
          </div>
        )}

        {/* Nudge chips */}
        <div className="nudges-section">
          <div className="nudges-label">Try asking</div>
          <div className="nudges-grid">
            {NUDGES.map((nudge) => (
              <button
                key={nudge}
                className="nudge-chip"
                disabled={!hasClasses || loading}
                onClick={() => {
                  setQuestion(nudge)
                  handleAsk(nudge)
                }}
              >
                {nudge}
              </button>
            ))}
          </div>
        </div>

        {/* Question input */}
        <div className="question-row">
          <input
            className="question-input"
            type="text"
            placeholder={hasClasses ? 'Or type your own question…' : 'Upload a script to unlock'}
            value={question}
            disabled={!hasClasses || loading}
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={handleKeyDown}
          />
          <button
            className="ask-btn"
            disabled={!hasClasses || !question.trim() || loading}
            onClick={() => handleAsk()}
          >
            {loading ? '…' : 'Ask →'}
          </button>
        </div>

        {/* Answer area */}
        <div className="answer-area">
          {loading && (
            <div className="answer-loading">
              <div className="spinner" />
              Searching class script and generating answer…
            </div>
          )}

          {error && (
            <div className="answer-error">⚠ {error}</div>
          )}

          {answer && !loading && (
            <div className="answer-card">
              <div className="answer-card-header">
                <span className="answer-badge">Answer</span>
                {selectedClass && (
                  <span style={{ fontSize: '0.75rem', color: 'var(--primary-dark)', marginLeft: 'auto' }}>
                    {selectedClass}
                  </span>
                )}
              </div>
              <div className="answer-body">{answer.text}</div>

              {answer.sources.length > 0 && (
                <>
                  <button
                    className="sources-toggle"
                    onClick={() => setShowSources((s) => !s)}
                  >
                    {answer.sources.length} source{answer.sources.length !== 1 ? 's' : ''} from class script
                    <span className={`sources-chevron ${showSources ? 'open' : ''}`}>▾</span>
                  </button>
                  {showSources && (
                    <div className="sources-list">
                      {answer.sources.map((s) => (
                        <div key={s.chunk_id} className="source-tag">
                          <span className="source-section">{s.section}</span>
                          <span>·</span>
                          <span>{s.section_title}</span>
                          <span style={{ marginLeft: 'auto', opacity: 0.6 }}>
                            {Math.round(s.relevance_score * 100)}% match
                          </span>
                        </div>
                      ))}
                    </div>
                  )}
                </>
              )}
            </div>
          )}

          {!loading && !answer && !error && hasClasses && (
            <div className="query-empty">
              <div className="query-empty-icon">💬</div>
              <div className="query-empty-text">
                Pick a nudge above or type a question.<br />
                Answers come directly from the class script.
              </div>
            </div>
          )}

          {!hasClasses && (
            <div className="query-empty">
              <div className="query-empty-icon">📚</div>
              <div className="query-empty-text">
                Once you add a class script, ask anything —<br />
                <em>"Explain position relative"</em>, <em>"Walk me through the Flexbox demo"</em>,<br />
                <em>"I didn't get the dry run — show me again"</em>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
