import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import { Toaster } from 'react-hot-toast'
import App from './App'
import './index.css'
import './stores/themeStore'

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <BrowserRouter>
      <App />
      <Toaster
        position="top-right"
        toastOptions={{
          style: {
            background: 'rgb(var(--elevated))',
            color: 'rgb(var(--ink))',
            border: '1px solid rgb(var(--line))',
            borderRadius: '12px',
            boxShadow: '0 10px 40px -12px rgba(44,24,16,0.2)',
          },
          success: {
            iconTheme: { primary: '#ea580c', secondary: '#fff' },
          },
          error: {
            iconTheme: { primary: '#e11d48', secondary: '#fff' },
          },
        }}
      />
    </BrowserRouter>
  </React.StrictMode>
)
