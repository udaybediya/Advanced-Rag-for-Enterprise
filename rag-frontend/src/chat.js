export const MAX_QUESTION_LENGTH = 2000 // the backend rejects longer messages

export function createMessage(from, text) {
  return { id: crypto.randomUUID(), from, text }
}

// The answered questions, as the backend expects them. An answer always follows its question.
export function getHistory(messages) {
  return messages.flatMap((message, index) =>
    message.from === 'assistant'
      ? [{ question: messages[index - 1].text, answer: message.text }]
      : [],
  )
}
