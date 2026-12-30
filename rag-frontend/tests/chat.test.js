import assert from 'node:assert/strict'
import { afterEach, test } from 'node:test'
import { sendMessage } from '../src/api.js'
import { createMessage, getHistory } from '../src/chat.js'

const realFetch = globalThis.fetch
afterEach(() => {
  globalThis.fetch = realFetch
})

test('history pairs each question with its answer and skips failed questions', () => {
  const messages = [
    createMessage('user', 'Hello'),
    createMessage('assistant', 'Hi'),
    { ...createMessage('user', 'Broken'), error: 'No answer.' },
    createMessage('user', 'Leave?'),
    createMessage('assistant', 'Twenty days'),
  ]
  assert.deepEqual(getHistory(messages), [
    { question: 'Hello', answer: 'Hi' },
    { question: 'Leave?', answer: 'Twenty days' },
  ])
})

test('sendMessage sends the message with its history', async () => {
  let call
  globalThis.fetch = async (url, options) => {
    call = { url, ...options }
    return Response.json({ answer: 'Thirty', chat_full: true })
  }
  const history = [{ question: 'Leave?', answer: 'Twenty days' }]
  assert.deepEqual(await sendMessage('And managers?', history), { answer: 'Thirty', chatFull: true })
  assert.equal(call.url, '/api/chat')
  assert.equal(call.method, 'POST')
  assert.equal(call.headers['Content-Type'], 'application/json')
  assert.deepEqual(JSON.parse(call.body), { message: 'And managers?', history })
})

test('sendMessage reports why there is no answer', async () => {
  globalThis.fetch = async () => Response.json({ detail: 'No credits.' }, { status: 503 })
  await assert.rejects(sendMessage('Hi', []), { message: 'No credits.' })

  globalThis.fetch = async () => new Response('Bad gateway', { status: 500 })
  await assert.rejects(sendMessage('Hi', []), /Check that the backend is running/)

  globalThis.fetch = async () => {
    throw new TypeError('Failed to fetch')
  }
  await assert.rejects(sendMessage('Hi', []), /reach the server/)
})
