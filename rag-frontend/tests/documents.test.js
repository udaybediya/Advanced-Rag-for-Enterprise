import assert from 'node:assert/strict'
import { afterEach, test } from 'node:test'
import * as api from '../src/api.js'
import * as documents from '../src/documents.js'
import { canEditDocuments } from '../src/users.js'

const realFetch = globalThis.fetch
afterEach(() => {
  globalThis.fetch = realFetch
})

function respondWith(response) {
  const calls = []
  globalThis.fetch = async (url, options) => {
    calls.push({ url, method: options?.method ?? 'GET' })
    if (response instanceof Error) throw response
    return response
  }
  return calls
}

const row = { id: 7, name: 'Notes.TXT', size: 5, type: 'txt', uploaded_time: '2026-12-29T10:00:00Z' }

test('a document from the server links to its file', () => {
  assert.equal(documents.fromServer(row).url, '/api/documents/7/file')
})

test('only text files are previewed as text', () => {
  assert.equal(documents.isTextFile('txt'), true)
  assert.equal(documents.isTextFile('csv'), true)
  assert.equal(documents.isTextFile('pdf'), false)
  assert.equal(documents.isTextFile('docx'), false)
})

test('describeText counts words and keeps short text whole', () => {
  assert.deepEqual(documents.describeText(' one  two\nthree '), {
    words: 3,
    preview: ' one  two\nthree ',
    truncated: false,
  })
})

test('describeText shortens long text', () => {
  const result = documents.describeText('a'.repeat(20001))
  assert.equal(result.preview.length, 20000)
  assert.equal(result.truncated, true)
})

test('deleteDocument sends a DELETE for that document and user', async () => {
  const calls = respondWith(new Response(null, { status: 204 }))
  await api.deleteDocument(7, 'ceo')
  assert.deepEqual(calls, [{ url: '/api/documents/7?user_id=ceo', method: 'DELETE' }])
})

test('deleteDocument accepts a document that is already gone', async () => {
  respondWith(Response.json({ detail: "This document doesn't exist." }, { status: 404 }))
  await api.deleteDocument(7, 'ceo')
})

test('deleteDocument fails when the server fails', async () => {
  respondWith(new Response('Internal Server Error', { status: 500 }))
  await assert.rejects(api.deleteDocument(7, 'ceo'), /couldn’t delete/)
})

test('deleteDocument fails when the server is unreachable', async () => {
  respondWith(new TypeError('fetch failed'))
  await assert.rejects(api.deleteDocument(7, 'ceo'), /couldn’t reach the server/i)
})

test('fetchDocumentText returns the file’s text', async () => {
  respondWith(new Response('héllo'))
  assert.equal(await api.fetchDocumentText('/api/documents/7/file'), 'héllo')
})

test('fetchDocumentText reports why the file is unavailable', async () => {
  respondWith(Response.json({ detail: 'This document\'s file is missing on the server.' }, { status: 404 }))
  await assert.rejects(api.fetchDocumentText('/api/documents/7/file'), /missing on the server/)
})

test('deleteDocument reports a missing permission', async () => {
  respondWith(Response.json({ detail: 'Only an admin or editor can do this.' }, { status: 403 }))
  await assert.rejects(api.deleteDocument(7, 'emp1'), /Only an admin or editor/)
})

test('fetchUsers returns the users with their permission', async () => {
  const rows = [{ user_id: 'hr', name: 'HR', permission: 'editor' }]
  const calls = respondWith(Response.json(rows))
  assert.deepEqual(await api.fetchUsers(), [{ id: 'hr', name: 'HR', permission: 'editor' }])
  assert.deepEqual(calls, [{ url: '/api/users', method: 'GET' }])
})

test('only admins and editors can change documents', () => {
  assert.equal(canEditDocuments({ permission: 'admin' }), true)
  assert.equal(canEditDocuments({ permission: 'editor' }), true)
  assert.equal(canEditDocuments({ permission: 'viewer' }), false)
  assert.equal(canEditDocuments(null), false)
})
