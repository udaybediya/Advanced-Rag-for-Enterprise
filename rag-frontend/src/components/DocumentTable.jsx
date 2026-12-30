import { formatDate, formatSize } from '../documents'

// Without onDelete, the documents can only be viewed.
export default function DocumentTable({ documents, onView, onDelete }) {
  return (
    <table className="table">
      <thead>
        <tr>
          <th scope="col">Name</th>
          <th scope="col" className="col-type">Type</th>
          <th scope="col" className="col-size">Size</th>
          <th scope="col" className="col-date">Uploaded</th>
          <th scope="col" className="col-actions">Actions</th>
        </tr>
      </thead>
      <tbody>
        {documents.map((doc) => (
          <tr key={doc.id}>
            <td>
              <div className="name-cell">
                <span className={`tag tag-${doc.ext}`} aria-hidden="true">{doc.ext}</span>
                <span className="name">{doc.name}</span>
              </div>
            </td>
            <td className="col-type">{doc.type}</td>
            <td className="col-size">{formatSize(doc.size)}</td>
            <td className="col-date">{formatDate(doc.uploadedAt)}</td>
            <td className="col-actions">
              <div className="actions">
                <button
                  type="button"
                  className="button button-quiet"
                  aria-label={`View ${doc.name}`}
                  onClick={() => onView(doc.id)}
                >
                  View
                </button>
                {onDelete && (
                  <button
                    type="button"
                    className="button button-danger"
                    aria-label={`Delete ${doc.name}`}
                    onClick={() => onDelete(doc)}
                  >
                    Delete
                  </button>
                )}
              </div>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}
