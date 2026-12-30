import { useState } from 'react'
import { deleteDocument, uploadDocument } from '../api'
import { createDocument, formatSize, getFileKey, getRejection } from '../documents'
import { canEditDocuments } from '../users'
import DeleteDialog from './DeleteDialog'
import DocumentDetails from './DocumentDetails'
import DocumentTable from './DocumentTable'
import UploadArea from './UploadArea'

export default function DocumentsPage({
  user,
  documents,
  setDocuments,
  loadStatus,
  onRetry,
  openId,
  setOpenId,
}) {
  const [problems, setProblems] = useState([])
  const [success, setSuccess] = useState(null)
  const [uploading, setUploading] = useState(false)
  const [toDelete, setToDelete] = useState(null)

  const canEdit = canEditDocuments(user)
  const openDocument = documents.find((doc) => doc.id === openId)
  const totalSize = documents.reduce((sum, doc) => sum + doc.size, 0)

  async function handleFiles(files) {
    if (files.length === 0) return
    const knownKeys = new Set(documents.map(getFileKey))
    const accepted = []
    const rejected = []

    for (const file of files) {
      const reason = getRejection(file, knownKeys)
      if (reason) {
        rejected.push(`${file.name}: ${reason}`)
      } else {
        knownKeys.add(getFileKey(file))
        accepted.push(file)
      }
    }

    setProblems([])
    setSuccess(null)
    setUploading(true)

    const added = []
    for (const file of accepted) {
      let doc
      try {
        doc = await createDocument(file)
      } catch {
        rejected.push(`${file.name}: the browser couldn’t read this file.`)
        continue
      }
      try {
        const { id } = await uploadDocument(file, user.id)
        added.push({ ...doc, id })
      } catch (error) {
        URL.revokeObjectURL(doc.url)
        rejected.push(`${file.name}: ${error.message}`)
      }
    }

    setUploading(false)
    setProblems(rejected)
    if (added.length === 1) setSuccess(`${added[0].name} uploaded successfully.`)
    if (added.length > 1) setSuccess(`${added.length} documents uploaded successfully.`)
    setDocuments((current) => {
      const addedIds = new Set(added.map((doc) => doc.id))
      return [...added, ...current.filter((doc) => !addedIds.has(doc.id))].sort((a, b) => b.id - a.id)
    })
  }

  // Throws if the backend couldn't delete it. The dialog shows the reason and stays open.
  async function handleDelete() {
    await deleteDocument(toDelete.id, user.id)
    if (toDelete.url.startsWith('blob:')) URL.revokeObjectURL(toDelete.url)
    setDocuments((current) => current.filter((doc) => doc.id !== toDelete.id))
    setToDelete(null)
    setOpenId(null)
  }

  return (
    <>
      {openDocument ? (
        <DocumentDetails
          key={openDocument.id}
          doc={openDocument}
          onBack={() => setOpenId(null)}
          onDelete={canEdit ? setToDelete : null}
        />
      ) : (
        <>
          <div className="page-header">
            <h1>Documents</h1>
            <p className="muted">
              {documents.length} {documents.length === 1 ? 'document' : 'documents'}, {formatSize(totalSize)}
            </p>
          </div>

          {canEdit && <UploadArea onFiles={handleFiles} uploading={uploading} />}

          <div role="status" className="upload-status">
            {success && (
              <div className="success">
                <strong>{success}</strong>
                <button type="button" className="button button-quiet" onClick={() => setSuccess(null)}>
                  Dismiss
                </button>
              </div>
            )}
          </div>

          {problems.length > 0 && (
            <div className="problems" role="alert">
              <div>
                <strong>Some files weren’t uploaded</strong>
                <ul>
                  {problems.map((problem, index) => (
                    <li key={index}>{problem}</li>
                  ))}
                </ul>
              </div>
              <button type="button" className="button button-quiet" onClick={() => setProblems([])}>
                Dismiss
              </button>
            </div>
          )}

          {loadStatus === 'failed' && (
            <div className="problems" role="alert">
              <strong>Couldn’t load your documents. Check that the backend is running.</strong>
              <button type="button" className="button button-quiet" onClick={onRetry}>
                Try again
              </button>
            </div>
          )}
          {loadStatus === 'loading' && <p className="empty">Loading documents…</p>}

          {documents.length > 0 && (
            <DocumentTable
              documents={documents}
              onView={setOpenId}
              onDelete={canEdit ? setToDelete : null}
            />
          )}
          {documents.length === 0 && loadStatus === 'ready' && (
            <p className="empty">{canEdit ? 'No documents yet. Upload one to see it here.' : 'No documents yet.'}</p>
          )}
        </>
      )}

      {toDelete && (
        <DeleteDialog doc={toDelete} onCancel={() => setToDelete(null)} onConfirm={handleDelete} />
      )}
    </>
  )
}
