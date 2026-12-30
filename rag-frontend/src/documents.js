const FILE_TYPES = {
  pdf: 'PDF document',
  docx: 'Word document',
  txt: 'Text file',
  md: 'Markdown file',
  csv: 'CSV file',
}
const TEXT_TYPES = ['txt', 'md', 'csv']
const PREVIEW_LIMIT = 20000

export const ACCEPT = Object.keys(FILE_TYPES).map((ext) => `.${ext}`).join(',')

function getExtension(name) {
  return name.includes('.') ? name.split('.').pop().toLowerCase() : ''
}

export function isTextFile(ext) {
  return TEXT_TYPES.includes(ext)
}

// What the details page shows about a text file's content.
export function describeText(text) {
  return {
    words: (text.match(/\S+/g) ?? []).length,
    preview: text.slice(0, PREVIEW_LIMIT),
    truncated: text.length > PREVIEW_LIMIT,
  }
}

const NO_TEXT = { words: null, preview: null, truncated: false }

// Files with the same name and size are treated as the same document.
export function getFileKey({ name, size }) {
  return `${name}-${size}`
}

export function getRejection(file, knownKeys) {
  if (!Object.hasOwn(FILE_TYPES, getExtension(file.name))) {
    return 'this file type isn’t supported. Use PDF, DOCX, TXT, MD or CSV.'
  }
  if (file.size === 0) return 'this file is empty.'
  if (knownKeys.has(getFileKey(file))) return 'this file is already in your library.'
  return null
}

// A document from the backend list. Its text is loaded when the document is opened.
export function fromServer(row) {
  const ext = getExtension(row.name)
  return {
    id: row.id,
    name: row.name,
    ext,
    type: FILE_TYPES[ext] ?? row.type,
    size: row.size,
    modifiedAt: null,
    uploadedAt: new Date(row.uploaded_time),
    url: `/api/documents/${row.id}/file`,
    ...NO_TEXT,
  }
}

// A document from a file picked in this browser. The backend gives it an id once it's uploaded.
export async function createDocument(file) {
  const ext = getExtension(file.name)
  const text = isTextFile(ext) ? describeText(await file.text()) : NO_TEXT

  return {
    id: null,
    name: file.name,
    ext,
    type: FILE_TYPES[ext],
    size: file.size,
    modifiedAt: new Date(file.lastModified),
    uploadedAt: new Date(),
    url: URL.createObjectURL(file),
    ...text,
  }
}

export function formatSize(bytes) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 ** 2) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / 1024 ** 2).toFixed(1)} MB`
}

export function formatDate(date) {
  return date.toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' })
}
