import { useEffect, useRef, useState } from 'react'
import { fetchDocumentText } from '../api'
import { describeText, formatDate, formatSize, isTextFile } from '../documents'
import { ChevronLeft } from 'lucide-react'

function Preview({ doc, text, error }) {
  if (text.preview !== null) {
    return (
      <>
        <pre className="preview preview-text" tabIndex={0}>{text.preview}</pre>
        {text.truncated && <p className="muted">Showing the beginning of this document.</p>}
      </>
    )
  }
  if (error) {
    return <p className="preview preview-none" role="alert">{error}</p>
  }
  if (isTextFile(doc.ext)) {
    return <p className="preview preview-none" role="status">Loading preview…</p>
  }
  if (doc.ext === 'pdf') {
    return <iframe className="preview" src={doc.url} title={`Preview of ${doc.name}`} />
  }
  return (
    <p className="preview preview-none">
      Word documents can’t be previewed in the browser. Download the file to read it.
    </p>
  )
}

export default function DocumentDetails({ doc, onBack, onDelete }) {
  const headingRef = useRef(null)

  // Move keyboard and screen reader users to the document they just opened.
  useEffect(() => headingRef.current.focus(), [])

  // A file uploaded on this page already has its text. Otherwise get it from the backend.
  const [text, setText] = useState(doc)
  const [error, setError] = useState(null)
  const needsText = isTextFile(doc.ext) && doc.preview === null

  useEffect(() => {
    if (!needsText) return
    let ignore = false
    fetchDocumentText(doc.url)
      .then((content) => {
        if (!ignore) setText(describeText(content))
      })
      .catch((reason) => {
        if (!ignore) setError(reason.message)
      })
    return () => {
      ignore = true
    }
  }, [needsText, doc.url])

  const info = [
    ['Type', doc.type],
    ['Size', formatSize(doc.size)],
    ['Uploaded', formatDate(doc.uploadedAt)],
  ]
  if (doc.modifiedAt !== null) info.push(['Last modified', formatDate(doc.modifiedAt)])
  if (text.words !== null) info.push(['Words', text.words.toLocaleString()])

  return (
    <>
      <button
        type="button"
        className="button button-quiet back"
        onClick={onBack}
      >
        <ChevronLeft size={18} />
        <span>Back to documents</span>
      </button>
      <section className="details">
        <header className="details-header">
          <h1 ref={headingRef} tabIndex={-1}>{doc.name}</h1>
          <div className="actions">
            <a className="button button-quiet" href={doc.url} download={doc.name}>
              Download
            </a>
            {onDelete && (
              <button type="button" className="button button-danger" onClick={() => onDelete(doc)}>
                Delete
              </button>
            )}
          </div>
        </header>
        <dl className="info">
          {info.map(([label, value]) => (
            <div key={label}>
              <dt>{label}</dt>
              <dd>{value}</dd>
            </div>
          ))}
        </dl>
        <Preview doc={doc} text={text} error={error} />
      </section>
    </>
  )
}
