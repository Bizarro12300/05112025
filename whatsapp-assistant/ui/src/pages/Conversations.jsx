import { useState, useEffect } from 'react'
import { getConversations, getConversation, deleteConversation } from '../services/api'

export default function Conversations() {
  const [conversations, setConversations] = useState([])
  const [selectedConv, setSelectedConv] = useState(null)
  const [messages, setMessages] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    loadConversations()
  }, [])

  const loadConversations = async () => {
    try {
      const response = await getConversations({ limit: 50 })
      setConversations(response.data)
    } catch (error) {
      console.error('Error loading conversations:', error)
    } finally {
      setLoading(false)
    }
  }

  const loadMessages = async (convId) => {
    try {
      const response = await getConversation(convId, { include_messages: true })
      setSelectedConv(response.data)
      setMessages(response.data.messages || [])
    } catch (error) {
      console.error('Error loading messages:', error)
    }
  }

  const handleDelete = async (id) => {
    if (window.confirm('¿Está seguro de eliminar esta conversación?')) {
      try {
        await deleteConversation(id)
        if (selectedConv?.id === id) {
          setSelectedConv(null)
          setMessages([])
        }
        loadConversations()
      } catch (error) {
        console.error('Error deleting conversation:', error)
        alert('Error al eliminar conversación')
      }
    }
  }

  if (loading) {
    return <div className="text-center py-12">Cargando...</div>
  }

  return (
    <div>
      <h1 className="text-3xl font-bold text-gray-900 mb-6">Conversaciones</h1>

      <div className="grid grid-cols-3 gap-6">
        {/* Conversations List */}
        <div className="col-span-1 bg-white shadow rounded-lg overflow-hidden">
          <div className="p-4 bg-gray-50 border-b">
            <h2 className="font-medium text-gray-900">Lista de Conversaciones</h2>
          </div>
          <div className="divide-y divide-gray-200 max-h-96 overflow-y-auto">
            {conversations.map((conv) => (
              <div
                key={conv.id}
                className={`p-4 cursor-pointer hover:bg-gray-50 ${
                  selectedConv?.id === conv.id ? 'bg-blue-50' : ''
                }`}
                onClick={() => loadMessages(conv.id)}
              >
                <div className="flex justify-between items-start">
                  <div>
                    <p className="text-sm font-medium text-gray-900">{conv.user_id}</p>
                    <p className="text-xs text-gray-500">
                      {new Date(conv.created_at).toLocaleDateString()}
                    </p>
                  </div>
                  <button
                    onClick={(e) => {
                      e.stopPropagation()
                      handleDelete(conv.id)
                    }}
                    className="text-red-600 hover:text-red-900 text-xs"
                  >
                    Eliminar
                  </button>
                </div>
                {conv.agent_name && (
                  <p className="text-xs text-gray-500 mt-1">Agente: {conv.agent_name}</p>
                )}
              </div>
            ))}
          </div>
        </div>

        {/* Messages */}
        <div className="col-span-2 bg-white shadow rounded-lg overflow-hidden">
          {selectedConv ? (
            <>
              <div className="p-4 bg-gray-50 border-b">
                <h2 className="font-medium text-gray-900">
                  Conversación con {selectedConv.user_id}
                </h2>
                {selectedConv.agent_name && (
                  <p className="text-sm text-gray-500">Agente: {selectedConv.agent_name}</p>
                )}
              </div>
              <div className="p-4 space-y-4 max-h-96 overflow-y-auto">
                {messages.map((msg) => (
                  <div
                    key={msg.id}
                    className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
                  >
                    <div
                      className={`max-w-md px-4 py-2 rounded-lg ${
                        msg.role === 'user'
                          ? 'bg-blue-600 text-white'
                          : msg.role === 'assistant'
                          ? 'bg-gray-200 text-gray-900'
                          : 'bg-yellow-100 text-gray-900'
                      }`}
                    >
                      <p className="text-xs font-medium mb-1 opacity-70">{msg.role}</p>
                      <p className="text-sm whitespace-pre-wrap">{msg.content}</p>
                      {msg.tool_calls && (
                        <p className="text-xs mt-2 opacity-70">
                          Tool: {msg.tool_calls.tool}
                        </p>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </>
          ) : (
            <div className="flex items-center justify-center h-96 text-gray-500">
              Selecciona una conversación para ver los mensajes
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
