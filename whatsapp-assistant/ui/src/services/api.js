import axios from 'axios'

const API_BASE_URL = '/api'

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Stats API
export const getStats = () => api.get('/stats/dashboard')

// Clients API
export const getClients = () => api.get('/clients/')
export const getClient = (id) => api.get(`/clients/${id}`)
export const createClient = (data) => api.post('/clients/', data)
export const updateClient = (id, data) => api.patch(`/clients/${id}`, data)
export const deleteClient = (id) => api.delete(`/clients/${id}`)
export const generatePrompt = (id) => api.post(`/clients/${id}/generate-prompt`)

// Agents API
export const getAgents = (params) => api.get('/agents/', { params })
export const getAgent = (id) => api.get(`/agents/${id}`)
export const createAgent = (data) => api.post('/agents/', data)
export const updateAgent = (id, data) => api.patch(`/agents/${id}`, data)
export const deleteAgent = (id) => api.delete(`/agents/${id}`)
export const addPermission = (agentId, data) => api.post(`/agents/${agentId}/permissions`, data)
export const removePermission = (agentId, toolName) => api.delete(`/agents/${agentId}/permissions/${toolName}`)

// Documents API
export const getDocuments = (params) => api.get('/documents/', { params })
export const getDocument = (id) => api.get(`/documents/${id}`)
export const uploadDocument = (clientId, file) => {
  const formData = new FormData()
  formData.append('file', file)
  return api.post(`/documents/upload?client_id=${clientId}`, formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  })
}
export const processDocument = (id) => api.post(`/documents/${id}/process`)
export const deleteDocument = (id) => api.delete(`/documents/${id}`)
export const getDocumentChunks = (id, params) => api.get(`/documents/${id}/chunks`, { params })

// Conversations API
export const getConversations = (params) => api.get('/conversations/', { params })
export const getConversation = (id, params) => api.get(`/conversations/${id}`, { params })
export const deleteConversation = (id) => api.delete(`/conversations/${id}`)
export const exportConversation = (id) => api.get(`/conversations/${id}/export`)

export default api
