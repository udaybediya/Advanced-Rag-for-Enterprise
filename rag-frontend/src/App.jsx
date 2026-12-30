import { useEffect, useState } from 'react'
import ChatPage from './components/ChatPage'
import DocumentsPage from './components/DocumentsPage'
import Header from './components/Header'
import Sidebar from './components/Sidebar'
import { fetchDocuments, fetchUsers } from './api'
import { fromServer } from './documents'
import './App.css'

function App() {
  const [page, setPage] = useState('documents')
  const [users, setUsers] = useState([])
  const [user, setUser] = useState(null) // null until the users are loaded
  const [documents, setDocuments] = useState([])
  const [loadStatus, setLoadStatus] = useState('loading') // loading, ready or failed
  const [loadAttempt, setLoadAttempt] = useState(0)
  const [openId, setOpenId] = useState(null)
  const [messages, setMessages] = useState([])

  useEffect(() => {
    document.title = `${page === 'chat' ? 'Chat' : 'Documents'} | Enterprise RAG`
  }, [page])

  useEffect(() => {
    Promise.all([fetchUsers(), fetchDocuments()])
      .then(([loadedUsers, rows]) => {
        setUsers(loadedUsers)
        setUser((current) => loadedUsers.find(({ id }) => id === current?.id) ?? loadedUsers[0] ?? null)
        setDocuments((current) => {
          // Keep documents already on the page, they may already have their text
          const currentIds = new Set(current.map((doc) => doc.id))
          const loaded = rows.filter((row) => !currentIds.has(row.id)).map(fromServer)
          return [...current, ...loaded].sort((a, b) => b.id - a.id)
        })
        setLoadStatus('ready')
      })
      .catch(() => setLoadStatus('failed'))
  }, [loadAttempt])

  function handleRetry() {
    setLoadStatus('loading')
    setLoadAttempt((attempt) => attempt + 1)
  }

  function handleNavigate(nextPage) {
    setPage(nextPage)
    setOpenId(null)
  }

  function handleSwitchUser(nextUser) {
    if (nextUser.id === user?.id) return
    setUser(nextUser)
    setMessages([])
  }

  return (
    <div className="app">
      <Header />
      <Sidebar
        page={page}
        onNavigate={handleNavigate}
        users={users}
        user={user}
        onSwitchUser={handleSwitchUser}
      />
      <main className="main">
        {page === 'chat' ? (
          <ChatPage key={user?.id} messages={messages} setMessages={setMessages} />
        ) : (
          <DocumentsPage
            user={user}
            documents={documents}
            setDocuments={setDocuments}
            loadStatus={loadStatus}
            onRetry={handleRetry}
            openId={openId}
            setOpenId={setOpenId}
          />
        )}
      </main>
    </div>
  )
}

export default App
