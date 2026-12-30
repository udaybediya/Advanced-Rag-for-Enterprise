const EDIT_PERMISSIONS = ['admin', 'editor']

// Only decides which buttons to show. The backend checks the permission again on every change.
export function canEditDocuments(user) {
  return EDIT_PERMISSIONS.includes(user?.permission)
}
