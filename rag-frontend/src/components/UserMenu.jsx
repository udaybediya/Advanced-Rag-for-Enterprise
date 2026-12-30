import { useEffect, useRef, useState } from 'react'

function UserIcon() {
  return (
    <svg className="nav-icon" viewBox="0 0 24 24" aria-hidden="true">
      <circle cx="12" cy="8" r="4" />
      <path d="M4 21c0-4 3.5-6 8-6s8 2 8 6" />
    </svg>
  )
}

export default function UserMenu({ users, user, onSwitchUser }) {
  const [isOpen, setIsOpen] = useState(false)
  const containerRef = useRef(null)
  const buttonRef = useRef(null)

  useEffect(() => {
    if (!isOpen) return

    function handlePointerDown(event) {
      if (!containerRef.current.contains(event.target)) setIsOpen(false)
    }
    function handleKeyDown(event) {
      if (event.key !== 'Escape') return
      setIsOpen(false)
      buttonRef.current.focus()
    }

    document.addEventListener('pointerdown', handlePointerDown)
    document.addEventListener('keydown', handleKeyDown)
    return () => {
      document.removeEventListener('pointerdown', handlePointerDown)
      document.removeEventListener('keydown', handleKeyDown)
    }
  }, [isOpen])

  function handleSelect(nextUser) {
    setIsOpen(false)
    buttonRef.current.focus()
    onSwitchUser(nextUser)
  }

  return (
    <div className="user" ref={containerRef}>
      {isOpen && (
        <div className="user-menu" id="user-menu">
          <p className="user-note">Switching user clears the chat.</p>
          <ul>
            {users.map((option) => (
              <li key={option.id}>
                <button
                  type="button"
                  className="nav-item"
                  aria-current={option.id === user.id ? 'true' : undefined}
                  onClick={() => handleSelect(option)}
                >
                  <UserIcon />
                  {option.name}
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}
      <button
        ref={buttonRef}
        type="button"
        className="nav-item user-button"
        aria-expanded={isOpen}
        aria-controls={isOpen ? 'user-menu' : undefined}
        onClick={() => setIsOpen(!isOpen)}
      >
        <UserIcon />
        <span>
          <span className="user-label">Signed in as </span>
          {user.name}
        </span>
        <svg className="nav-icon user-chevron" viewBox="0 0 24 24" aria-hidden="true">
          <path d="M7 10l5-5 5 5M7 14l5 5 5-5" />
        </svg>
      </button>
    </div>
  )
}
