import { useEffect, useRef, useState } from 'react'
import { api } from '../api'

export default function Login({ onSuccess }) {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [erro, setErro] = useState('')
  const [enviando, setEnviando] = useState(false)
  const [mostrarSenha, setMostrarSenha] = useState(false)
  const [capsLockAtivo, setCapsLockAtivo] = useState(false)
  const [lembrarUsuario, setLembrarUsuario] = useState(true)
  const usuarioRef = useRef(null)

  useEffect(() => {
    const saved = localStorage.getItem('remembered_username')
    if (saved) setUsername(saved)
    if (usuarioRef.current) usuarioRef.current.focus()
  }, [])

  function traduzirErroLogin(err) {
    if (err?.status === 401) return 'Usuário ou senha inválidos.'
    if (err?.status === 400) return 'Preencha usuário e senha corretamente.'
    if (err?.status >= 500) return 'Servidor indisponível no momento. Tente novamente.'
    if (String(err?.message || '').toLowerCase().includes('failed to fetch')) {
      return 'Não foi possível conectar à API. Verifique se o backend está ligado.'
    }
    return err?.message || 'Falha no login.'
  }

  async function handleSubmit(e) {
    e.preventDefault()
    const userTrim = username.trim()
    if (!userTrim || !password) {
      setErro('Preencha usuário e senha para continuar.')
      return
    }
    setErro('')
    setEnviando(true)
    try {
      await api.login(userTrim, password)
      if (lembrarUsuario) {
        localStorage.setItem('remembered_username', userTrim)
      } else {
        localStorage.removeItem('remembered_username')
      }
      if (onSuccess) onSuccess()
    } catch (err) {
      setErro(traduzirErroLogin(err))
    } finally {
      setEnviando(false)
    }
  }

  return (
    <div className="login-page">
      <div className="card login-card">
        <h1 className="login-title">Sistema de Avaliação</h1>
        <p className="login-subtitle">
          Entre com seu usuário para acessar o módulo de avaliação de fornecedores.
        </p>
        <form onSubmit={handleSubmit} noValidate>
        <div className="form-group">
          <label htmlFor="login-usuario">Usuário</label>
          <input
            id="login-usuario"
            ref={usuarioRef}
            type="text"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            required
            autoComplete="username"
            aria-invalid={Boolean(erro)}
            disabled={enviando}
          />
        </div>
        <div className="form-group">
          <label htmlFor="login-senha">Senha</label>
          <div className="input-password-wrap">
            <input
              id="login-senha"
              type={mostrarSenha ? 'text' : 'password'}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              onKeyUp={(e) => setCapsLockAtivo(Boolean(e.getModifierState?.('CapsLock')))}
              onBlur={() => setCapsLockAtivo(false)}
              required
              autoComplete="current-password"
              aria-invalid={Boolean(erro)}
              disabled={enviando}
            />
            <button
              type="button"
              className="btn btn-secondary btn-password-toggle"
              onClick={() => setMostrarSenha((v) => !v)}
              disabled={enviando}
              aria-label={mostrarSenha ? 'Ocultar senha' : 'Mostrar senha'}
              title={mostrarSenha ? 'Ocultar senha' : 'Mostrar senha'}
            >
              <svg
                className="eye-icon"
                viewBox="0 0 24 24"
                width="18"
                height="18"
                aria-hidden="true"
                focusable="false"
              >
                <path
                  d="M12 5c-5.5 0-9.5 4.8-10.7 6.5a.8.8 0 000 1C2.5 14.2 6.5 19 12 19s9.5-4.8 10.7-6.5a.8.8 0 000-1C21.5 9.8 17.5 5 12 5zm0 12c-4.4 0-7.8-3.7-9.1-5 1.3-1.3 4.7-5 9.1-5s7.8 3.7 9.1 5c-1.3 1.3-4.7 5-9.1 5z"
                  fill="currentColor"
                />
                <path
                  d="M12 8.5A3.5 3.5 0 1015.5 12 3.5 3.5 0 0012 8.5zm0 5.5A2 2 0 1114 12a2 2 0 01-2 2z"
                  fill="currentColor"
                />
                {mostrarSenha && (
                  <path
                    d="M4 4l16 16"
                    stroke="currentColor"
                    strokeWidth="1.8"
                    strokeLinecap="round"
                  />
                )}
              </svg>
            </button>
          </div>
          {capsLockAtivo && (
            <div className="login-hint">Caps Lock está ativado.</div>
          )}
        </div>
        <div className="login-options">
          <label className="login-checkbox">
            <input
              type="checkbox"
              checked={lembrarUsuario}
              onChange={(e) => setLembrarUsuario(e.target.checked)}
              disabled={enviando}
            />
            <span>Lembrar usuário neste navegador</span>
          </label>
        </div>
        {erro && <div className="error">{erro}</div>}
        <button type="submit" className="btn btn-primary login-submit" disabled={enviando}>
          {enviando ? 'Entrando...' : 'Entrar'}
        </button>
        </form>
      </div>
    </div>
  )
}
