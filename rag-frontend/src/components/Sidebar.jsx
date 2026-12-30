import UserMenu from './UserMenu'

function DocumentsIcon() {
  return (
    <svg className="nav-icon" viewBox="0 0 24 24" aria-hidden="true">
      <path d="M6 3h8l5 5v13H6zM14 3v5h5M9 13h7M9 17h5" />
    </svg>
  )
}

function ChatIcon() {
  return (
    <svg className="nav-icon" viewBox="0 0 24 24" aria-hidden="true">
      <path d="M4 5h16v11H11l-5 4v-4H4z" />
    </svg>
  )
}

const ITEMS = [
  { page: 'documents', label: 'Documents', Icon: DocumentsIcon },
  { page: 'chat', label: 'Chat', Icon: ChatIcon },
]

export default function Sidebar({ page, onNavigate, users, user, onSwitchUser }) {
  return (
    <div className="sidebar">
      <nav className="nav" aria-label="Main">
        {ITEMS.map(({ page: itemPage, label, Icon }) => (
          <button
            key={itemPage}
            type="button"
            className="nav-item"
            aria-current={itemPage === page ? 'page' : undefined}
            onClick={() => onNavigate(itemPage)}
          >
            <Icon />
            {label}
          </button>
        ))}
      </nav>
      {user && <UserMenu users={users} user={user} onSwitchUser={onSwitchUser} />}
    </div>
  )
}
