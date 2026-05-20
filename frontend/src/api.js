async function handleResponse(res) {
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new Error(body.detail || `Request failed (${res.status})`)
  }
  return res.json()
}

export async function fetchClasses() {
  return handleResponse(await fetch('/api/v1/scripts'))
}

export async function ingestText(content, sourceName) {
  return handleResponse(
    await fetch('/api/v1/scripts/ingest', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ content, source_name: sourceName || null }),
    })
  )
}

export async function uploadFile(file) {
  const fd = new FormData()
  fd.append('file', file)
  return handleResponse(await fetch('/api/v1/scripts/upload', { method: 'POST', body: fd }))
}

export async function askQuestion(query, classFilter) {
  return handleResponse(
    await fetch('/api/v1/query', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query, class_filter: classFilter || null, top_k: 5 }),
    })
  )
}
