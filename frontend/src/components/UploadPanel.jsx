import { useState, useRef } from 'react'
import { ingestText, uploadFile } from '../api'

export default function UploadPanel({ classes, chunkCounts, onIngested }) {
  const [tab, setTab] = useState('file')
  const [dragOver, setDragOver] = useState(false)
  const [selectedFile, setSelectedFile] = useState(null)
  const [pasteText, setPasteText] = useState('')
  const [sourceName, setSourceName] = useState('')
  const [loading, setLoading] = useState(false)
  const [status, setStatus] = useState(null) // { type: 'success'|'error', message }
  const fileInputRef = useRef()

  const handleFile = (file) => {
    if (!file) return
    setSelectedFile(file)
    setStatus(null)
  }

  const handleDrop = (e) => {
    e.preventDefault()
    setDragOver(false)
    const file = e.dataTransfer.files[0]
    if (file) handleFile(file)
  }

  const handleSubmit = async () => {
    setLoading(true)
    setStatus(null)
    try {
      let result
      if (tab === 'file') {
        if (!selectedFile) { setStatus({ type: 'error', message: 'Please select a file.' }); return }
        result = await uploadFile(selectedFile)
      } else {
        if (!pasteText.trim()) { setStatus({ type: 'error', message: 'Please paste a script.' }); return }
        result = await ingestText(pasteText, sourceName.trim() || null)
      }
      setStatus({ type: 'success', message: `✓ ${result.message}` })
      onIngested(result.class_name, result.chunks_added)
      if (tab === 'file') setSelectedFile(null)
      else setPasteText('')
      setSourceName('')
    } catch (err) {
      setStatus({ type: 'error', message: err.message })
    } finally {
      setLoading(false)
    }
  }

  const canSubmit = !loading && (tab === 'file' ? !!selectedFile : pasteText.trim().length > 50)

  return (
    <div className="card">
      <div className="card-header">
        <div className="card-title">Add a class script</div>
        <div className="card-subtitle">Upload the script your instructor followed</div>
      </div>

      <div className="card-body">
        {/* Tab switcher */}
        <div className="tabs">
          <button className={`tab-btn ${tab === 'file' ? 'active' : ''}`} onClick={() => setTab('file')}>
            Upload file
          </button>
          <button className={`tab-btn ${tab === 'paste' ? 'active' : ''}`} onClick={() => setTab('paste')}>
            Paste text
          </button>
        </div>

        {/* File tab */}
        {tab === 'file' && (
          <label
            className={`drop-zone ${dragOver ? 'drag-over' : ''} ${selectedFile ? 'file-selected' : ''}`}
            onDragOver={(e) => { e.preventDefault(); setDragOver(true) }}
            onDragLeave={() => setDragOver(false)}
            onDrop={handleDrop}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept=".txt,.md,.docx"
              onChange={(e) => handleFile(e.target.files[0])}
            />
            {selectedFile ? (
              <>
                <div className="drop-icon">📄</div>
                <div className="selected-file">{selectedFile.name}</div>
                <div className="drop-hint" style={{ marginTop: 6 }}>Click to change file</div>
              </>
            ) : (
              <>
                <div className="drop-icon">📂</div>
                <div className="drop-label">Drag &amp; drop your script here</div>
                <div className="drop-hint">or click to browse · .txt, .md, or .docx</div>
              </>
            )}
          </label>
        )}

        {/* Paste tab */}
        {tab === 'paste' && (
          <>
            <textarea
              className="script-textarea"
              placeholder="Paste the full class script here…"
              value={pasteText}
              onChange={(e) => setPasteText(e.target.value)}
            />
            <input
              className="source-input"
              placeholder="Script label (optional, e.g. Class 4)"
              value={sourceName}
              onChange={(e) => setSourceName(e.target.value)}
            />
          </>
        )}

        <button className="btn-primary" disabled={!canSubmit} onClick={handleSubmit}>
          {loading ? 'Processing…' : '↑ Add script'}
        </button>

        {status && <div className={`status ${status.type}`}>{status.message}</div>}

        {/* Ingested script list */}
        {classes.length > 0 && (
          <div className="script-list">
            <div className="script-list-label">In memory</div>
            {classes.map((cls) => (
              <div key={cls} className="script-item">
                <span className="script-dot" />
                <span>{cls}</span>
                {chunkCounts[cls] && (
                  <span className="script-chunks">{chunkCounts[cls]} chunks</span>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
