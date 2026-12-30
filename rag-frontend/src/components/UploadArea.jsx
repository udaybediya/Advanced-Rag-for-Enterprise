import { useRef, useState } from 'react'
import { ACCEPT } from '../documents'

export default function UploadArea({ onFiles, uploading }) {
  const inputRef = useRef(null)
  const [dragging, setDragging] = useState(false)

  function handleDrop(event) {
    event.preventDefault()
    setDragging(false)
    if (uploading) return
    onFiles([...event.dataTransfer.files])
  }

  function handleChange(event) {
    onFiles([...event.target.files])
    event.target.value = '' // lets the same file be picked again after deletion
  }

  return (
    <div
      className={`upload ${dragging ? 'upload-active' : ''}`}
      onDragOver={(event) => {
        event.preventDefault()
        setDragging(true)
      }}
      onDragLeave={(event) => {
        if (!event.currentTarget.contains(event.relatedTarget)) setDragging(false)
      }}
      onDrop={handleDrop}
    >
      <div>
        <p className="upload-title">{dragging ? 'Drop to upload' : 'Drop files here to add them'}</p>
        <p className="muted">PDF, Word, text, Markdown or CSV</p>
      </div>
      <button
        type="button"
        className="button"
        disabled={uploading}
        onClick={() => inputRef.current.click()}
      >
        {uploading ? 'Uploading…' : 'Upload documents'}
      </button>
      <input
        ref={inputRef}
        type="file"
        multiple
        hidden
        accept={ACCEPT}
        aria-label="Upload documents"
        onChange={handleChange}
      />
    </div>
  )
}
