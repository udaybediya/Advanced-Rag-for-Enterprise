import { Fragment, useEffect, useRef, useState } from 'react'
import { sendMessage } from '../api'
import { MAX_QUESTION_LENGTH, createMessage, getHistory } from '../chat'

export default function ChatPage({ messages, setMessages }) {
  const [draft, setDraft] = useState('')
  const listRef = useRef(null)
  const inputRef = useRef(null)

  // A question in last place is still waiting, unless it failed.
  const last = messages.at(-1)
  const isWaiting = last?.from === 'user' && !last.error
  const isFull = last?.chatFull === true
  const canSend = draft.trim() !== '' && !isWaiting

  // Runs again after a full chat is cleared, because the input is back
  useEffect(() => {
    inputRef.current?.focus()
  }, [isFull])

  useEffect(() => {
    listRef.current.scrollTop = listRef.current.scrollHeight
  }, [messages])

  async function ask(question, history) {
    let update
    try {
      const { answer, chatFull } = await sendMessage(question.text, history)
      update = (current) => [...current, { ...createMessage('assistant', answer), chatFull }]
    } catch (error) {
      update = (current) =>
        current.map((message) =>
          message.id === question.id ? { ...message, error: error.message } : message,
        )
    }
    // A new chat or another user clears the messages, so drop a reply whose question is gone.
    setMessages((current) =>
      current.some((message) => message.id === question.id) ? update(current) : current,
    )
  }

  function handleSend(event) {
    event.preventDefault()
    if (!canSend) return

    const question = createMessage('user', draft.trim())
    setMessages((current) => [...current, question])
    setDraft('')
    inputRef.current.focus()
    ask(question, getHistory(messages))
  }

  function handleRetry() {
    const question = createMessage('user', last.text)
    setMessages((current) => [...current.slice(0, -1), question])
    inputRef.current.focus()
    ask(question, getHistory(messages))
  }

  function handleNewChat() {
    setMessages([])
    inputRef.current?.focus()
  }

  function handleKeyDown(event) {
    // isComposing: Enter is confirming a word in an input method, not sending.
    if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
      handleSend(event)
    }
  }

  return (
    <section className="chat">
      <div className="page-header">
        <h1>Chat</h1>
        <button
          type="button"
          className="button button-quiet"
          onClick={handleNewChat}
          disabled={messages.length === 0}
        >
          New chat
        </button>
      </div>

      <div
        ref={listRef}
        className="chat-messages"
        role="log"
        aria-label="Conversation"
        tabIndex={0}
      >
        {messages.length === 0 && (
          <div className="chat-empty">
            <h2>Ask about your documents</h2>
            <p>Type a question below to start.</p>
          </div>
        )}
        {messages.map((message) => (
          <Fragment key={message.id}>
            <div className={`message message-${message.from}`}>
              <span className="visually-hidden">
                {message.from === 'user' ? 'You: ' : 'Assistant: '}
              </span>
              {message.text}
            </div>
            {message.error && (
              <div className="message-error">
                {message.error}
                {message === last && (
                  <button type="button" className="button button-quiet" onClick={handleRetry}>
                    Try again
                  </button>
                )}
              </div>
            )}
          </Fragment>
        ))}
        {isWaiting && (
          <div className="message message-assistant typing">
            <span className="visually-hidden">Assistant is typing</span>
            <i />
            <i />
            <i />
          </div>
        )}
      </div>

      {isFull ? (
        <div className="chat-full" role="alert">
          <strong>This chat has reached its limit. Please start a new chat.</strong>
          <button type="button" className="button" onClick={handleNewChat}>
            New chat
          </button>
        </div>
      ) : (
        <form className="chat-form" onSubmit={handleSend}>
          <textarea
            ref={inputRef}
            className="chat-input"
            rows={1}
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask a question"
            aria-label="Your question"
            maxLength={MAX_QUESTION_LENGTH}
          />
          <button type="submit" className="button" disabled={!canSend}>
            Send
          </button>
        </form>
      )}
    </section>
  )
}
