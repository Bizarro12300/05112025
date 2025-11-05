import { BrowserRouter as Router, Routes, Route, Link } from 'react-router-dom'
import Dashboard from './pages/Dashboard'
import Agents from './pages/Agents'
import Clients from './pages/Clients'
import Documents from './pages/Documents'
import Conversations from './pages/Conversations'

function App() {
  return (
    <Router>
      <div className="min-h-screen bg-gray-100">
        {/* Navigation */}
        <nav className="bg-white shadow-lg">
          <div className="max-w-7xl mx-auto px-4">
            <div className="flex justify-between h-16">
              <div className="flex space-x-8">
                <Link to="/" className="flex items-center px-2 text-gray-700 hover:text-blue-600">
                  Dashboard
                </Link>
                <Link to="/clients" className="flex items-center px-2 text-gray-700 hover:text-blue-600">
                  Clientes
                </Link>
                <Link to="/agents" className="flex items-center px-2 text-gray-700 hover:text-blue-600">
                  Agentes
                </Link>
                <Link to="/documents" className="flex items-center px-2 text-gray-700 hover:text-blue-600">
                  Documentos
                </Link>
                <Link to="/conversations" className="flex items-center px-2 text-gray-700 hover:text-blue-600">
                  Conversaciones
                </Link>
              </div>
            </div>
          </div>
        </nav>

        {/* Main Content */}
        <main className="max-w-7xl mx-auto py-6 px-4 sm:px-6 lg:px-8">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/clients" element={<Clients />} />
            <Route path="/agents" element={<Agents />} />
            <Route path="/documents" element={<Documents />} />
            <Route path="/conversations" element={<Conversations />} />
          </Routes>
        </main>
      </div>
    </Router>
  )
}

export default App
