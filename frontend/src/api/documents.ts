import client from './client'

export interface DocumentItem {
  id: number
  filename: string
  file_type: string
  file_size: number
  status: string
  chunk_count: number
  error_message: string | null
  uploaded_by: number
  created_at: string
  updated_at: string
}

export interface DocumentListResponse {
  items: DocumentItem[]
  total: number
  page: number
  page_size: number
}

export interface DocumentStats {
  total_documents: number
  total_chunks: number
  total_size: number
  ready_count: number
  pending_count: number
  failed_count: number
}

export async function getDocuments(
  page = 1,
  pageSize = 20,
  status?: string
): Promise<DocumentListResponse> {
  const params: Record<string, string | number> = { page, page_size: pageSize }
  if (status) params.status = status
  const { data } = await client.get('/documents', { params })
  return data
}

export async function uploadDocument(file: File): Promise<DocumentItem> {
  const formData = new FormData()
  formData.append('file', file)
  const { data } = await client.post('/documents/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 120000,
  })
  return data
}

export async function deleteDocument(id: number): Promise<void> {
  await client.delete(`/documents/${id}`)
}

export async function getDocumentStats(): Promise<DocumentStats> {
  const { data } = await client.get('/documents/stats')
  return data
}
