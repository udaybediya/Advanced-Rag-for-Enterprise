export async function fetchUsers() {
  const response = await fetch('/api/users')
  if (!response.ok) throw new Error('Could not load users')
  const rows = await response.json()
  return rows.map(({ user_id, name, permission }) => ({ id: user_id, name, permission }))
}

export async function fetchDocuments() {
  const response = await fetch('/api/documents')
  if (!response.ok) throw new Error('Could not load documents')
  return response.json()
}

export async function uploadDocument(file, userId) {
  const body = new FormData()
  body.append('file', file)
  body.append('user_id', userId)

  let response
  try {
    response = await fetch('/api/documents', { method: 'POST', body })
  } catch {
    throw new Error('couldn’t reach the server. Try again.')
  }

  const data = await response.json().catch(() => null)
  if (!response.ok) {
    throw new Error(
      typeof data?.detail === 'string'
        ? data.detail
        : 'the server couldn’t save this file. Check that the backend is running.',
    )
  }
  return data
}

export async function deleteDocument(id, userId) {
  let response
  try {
    response = await fetch(`/api/documents/${id}?user_id=${encodeURIComponent(userId)}`, {
      method: 'DELETE',
    })
  } catch {
    throw new Error('Couldn’t reach the server. Try again.')
  }
  if (response.status === 403) {
    const data = await response.json().catch(() => null)
    throw new Error(data?.detail ?? 'You don’t have permission to delete documents.')
  }
  // 404 means it was already deleted, for example in another tab
  if (!response.ok && response.status !== 404) {
    throw new Error('The server couldn’t delete this document. Try again.')
  }
}

export async function fetchDocumentText(url) {
  let response
  try {
    response = await fetch(url)
  } catch {
    throw new Error('Couldn’t reach the server. Try again.')
  }
  if (!response.ok) {
    const data = await response.json().catch(() => null)
    throw new Error(
      typeof data?.detail === 'string' ? data.detail : 'The server couldn’t load this document.',
    )
  }
  return response.text()
}

export async function sendMessage(message, history) {
  let response
  try {
    response = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message, history }),
    })
  } catch {
    throw new Error('Couldn’t reach the server. Try again.')
  }
  const data = await response.json().catch(() => null)
  if (!response.ok || !data) {
    throw new Error(
      typeof data?.detail === 'string'
        ? data.detail
        : 'The server couldn’t answer. Check that the backend is running.',
    )
  }
  return { answer: data.answer, chatFull: data.chat_full }
}
