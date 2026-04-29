import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import App from './App'
import './index.css'

// React Router: basename com barra inicial e sem barra final (exceto raiz '/').
const rawBasename = import.meta.env.VITE_BASENAME || '/'
const basename =
  rawBasename === '/' ? '/' : rawBasename.replace(/\/+$/, '') || '/'

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <BrowserRouter basename={basename}>
      <App />
    </BrowserRouter>
  </React.StrictMode>,
)
