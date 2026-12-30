import { useEffect, useRef, useState } from 'react'

export default function DeleteDialog({ doc, onCancel, onConfirm }) {
  const dialogRef = useRef(null)
  const [deleting, setDeleting] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    const dialog = dialogRef.current
    dialog.showModal()
    return () => dialog.close()
  }, [])

  async function handleConfirm() {
    setDeleting(true)
    setError(null)
    try {
      await onConfirm() // closes this dialog when it succeeds
    } catch (reason) {
      setError(reason.message)
      setDeleting(false)
    }
  }

  return (
    <dialog
      ref={dialogRef}
      className="dialog"
      aria-labelledby="delete-title"
      onCancel={(event) => {
        event.preventDefault()
        if (!deleting) onCancel()
      }}
    >
      <h2 id="delete-title">Delete this document?</h2>
      <p>{doc.name} will be permanently deleted.</p>
      {error && <p className="dialog-error" role="alert">{error}</p>}
      <div className="actions">
        <button type="button" className="button button-quiet" disabled={deleting} onClick={onCancel}>
          Cancel
        </button>
        <button type="button" className="button button-delete" disabled={deleting} onClick={handleConfirm}>
          {deleting ? 'Deleting…' : 'Delete'}
        </button>
      </div>
    </dialog>
  )
}
