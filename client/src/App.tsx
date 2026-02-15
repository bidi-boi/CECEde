import { useState, useEffect } from 'react'
import axios from 'axios'
import './index.css'

function App() {
  const [status, setStatus] = useState<string>('Loading...')

  useEffect(() => {
    const fetchStatus = async () => {
      try {
        const response = await axios.get('http://localhost:8000/')
        if (response.data && response.data.status) {
          setStatus(response.data.status)
        } else {
          setStatus('Invalid response')
        }
      } catch (error) {
        console.error('Error fetching status:', error)
        setStatus('Error connecting to API')
      }
    }

    fetchStatus()
  }, [])

  return (
    <div className="min-h-screen bg-gray-100 flex flex-col items-center justify-center p-4">
      <div className="bg-white shadow-lg rounded-lg p-8 max-w-md w-full text-center">
        <h1 className="text-2xl font-bold text-gray-800 mb-4">CECEde Dashboard</h1>

        <div className="mb-6 p-4 bg-blue-50 rounded-md border border-blue-100">
          <p className="text-sm text-gray-500 uppercase font-semibold">API Status</p>
          <p className="text-xl text-blue-600 font-bold mt-1" data-testid="status-display">
            {status}
          </p>
        </div>

        <div className="mt-6 border-t pt-6">
          <h2 className="text-lg font-semibold text-gray-700 mb-4">Data Upload</h2>
          <button
            className="w-full bg-indigo-600 hover:bg-indigo-700 text-white font-bold py-3 px-4 rounded transition duration-200 flex items-center justify-center gap-2"
          >
            <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
            </svg>
            Upload File
          </button>
        </div>
      </div>
    </div>
  )
}

export default App
