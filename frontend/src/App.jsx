import { useState, useEffect } from 'react'
import { Routes, Route, Navigate, NavLink, useNavigate, useLocation, useSearchParams } from 'react-router-dom'
import { KeyRound, LogOut, ChevronDown } from 'lucide-react'
import { api, getToken } from './api'
import iadvhLogo from './assets/iadvh_logo_transparente.png'
import Login from './pages/Login'
import AvaliacoesList from './pages/AvaliacoesList'
import AvaliacaoForm from './pages/AvaliacaoForm'
import AvaliacaoDetail from './pages/AvaliacaoDetail'
import AlterarSenha from './pages/AlterarSenha'
import Admin from './pages/Admin'
import { ADMIN_TABS, adminHrefForTab } from './pages/admin/adminTabs'

export default function App() {
  const [token, setToken] = useState(() => localStorage.getItem('token'))
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(!!getToken())
  const navigate = useNavigate()
  const location = useLocation()
  const [searchParams] = useSearchParams()

  useEffect(() => {
    if (!token) {
      setLoading(false)
      return
    }
    api.getMe()
      .then(setUser)
      .catch(() => {
        api.logout()
        setToken(null)
        setUser(null)
      })
      .finally(() => setLoading(false))
  }, [token])

  const handleLoginSuccess = () => {
    setToken(localStorage.getItem('token'))
    navigate('/', { replace: true })
  }

  const handleLogout = () => {
    api.logout()
    setToken(null)
    setUser(null)
    navigate('/login', { replace: true })
  }

  const nomeCompleto =
    user?.nome_completo ||
    user?.perfil?.nome_completo ||
    user?.username ||
    ''

  const header = (
    <header className="app-header">
      <div className="app-header__inner">
        <div className="app-header__left">
          <img src={iadvhLogo} alt="IADVH" className="app-header__logo" />
          <div className="app-header__titles">
            <div className="app-header__title1">Sistema de Avaliação</div>
            <div className="app-header__title2">Gestão de avaliações de fornecedores</div>
          </div>
        </div>

        <div className="app-header__right">
          {nomeCompleto && <span className="app-header__user">{nomeCompleto}</span>}
          {token && (
            <button
              type="button"
              className="btn btn-warning header-action-btn header-action-btn--warning"
              onClick={() => navigate('/alterar-senha')}
            >
              <KeyRound size={18} strokeWidth={2.1} />
              <span>Alterar Senha</span>
            </button>
          )}
          <button type="button" className="btn btn-danger header-action-btn header-action-btn--danger" onClick={handleLogout}>
            <LogOut size={18} strokeWidth={2.1} />
            <span>Sair</span>
          </button>
        </div>
      </div>
    </header>
  )

  // Sem token: só tela de login (sem redirect, só troca de conteúdo)
  if (!token) {
    return (
      <>
        {header}
        <div className="app">
          <Routes>
            <Route path="/login" element={<Login onSuccess={handleLoginSuccess} />} />
            <Route path="*" element={<Navigate to="/login" replace />} />
          </Routes>
        </div>
      </>
    )
  }

  if (loading) {
    return (
      <>
        {header}
        <div className="app loading">Carregando...</div>
      </>
    )
  }

  if (!user) {
    return (
      <>
        {header}
        <div className="app">
          <Routes>
            <Route path="/login" element={<Login onSuccess={handleLoginSuccess} />} />
            <Route path="*" element={<Navigate to="/login" replace />} />
          </Routes>
        </div>
      </>
    )
  }

  const perfil = user?.perfil?.perfil
  const adminTabAtivo = searchParams.get('tab') || 'dashboard'
  const isAdmin = perfil === 'admin' || user?.is_superuser === true
  const podeCriarAvaliacao = perfil === 'avaliador' || perfil === 'usuario'
  const emSecaoAvaliacoes =
    location.pathname === '/' ||
    location.pathname === '/nova' ||
    location.pathname.startsWith('/avaliacao/')
  const appClassName = `app${location.pathname.startsWith('/admin') ? ' app--admin-denso' : ''}`

  return (
    <>
      {header}
      <div className={appClassName}>
        <nav className="top-nav">
          <div className="top-nav__links">
            {podeCriarAvaliacao ? (
              <div className="top-nav__dropdown">
                <NavLink
                  to="/"
                  end
                  className={() =>
                    `top-nav__link top-nav__dropdown-trigger${emSecaoAvaliacoes ? ' is-active' : ''}`
                  }
                >
                  Avaliações
                  <ChevronDown
                    size={16}
                    strokeWidth={2}
                    className="top-nav__dropdown-chevron"
                    aria-hidden
                  />
                </NavLink>
                <ul className="top-nav__dropdown-menu" role="menu">
                  <li role="none">
                    <NavLink
                      to="/"
                      end
                      role="menuitem"
                      className={({ isActive }) =>
                        `top-nav__dropdown-item${isActive ? ' is-active' : ''}`
                      }
                    >
                      Lista de avaliações
                    </NavLink>
                  </li>
                  <li role="none">
                    <NavLink
                      to="/nova"
                      role="menuitem"
                      className={({ isActive }) =>
                        `top-nav__dropdown-item${isActive ? ' is-active' : ''}`
                      }
                    >
                      Nova avaliação
                    </NavLink>
                  </li>
                </ul>
              </div>
            ) : (
              <NavLink
                to="/"
                end
                className={({ isActive }) => `top-nav__link${isActive ? ' is-active' : ''}`}
              >
                Avaliações
              </NavLink>
            )}
            {isAdmin && (
              <div className="top-nav__dropdown">
                <NavLink
                  to="/admin"
                  className={({ isActive }) =>
                    `top-nav__link top-nav__dropdown-trigger${isActive ? ' is-active' : ''}`
                  }
                >
                  Administração
                  <ChevronDown
                    size={16}
                    strokeWidth={2}
                    className="top-nav__dropdown-chevron"
                    aria-hidden
                  />
                </NavLink>
                <ul className="top-nav__dropdown-menu" role="menu">
                  {ADMIN_TABS.map((t) => (
                    <li key={t.id} role="none">
                      <NavLink
                        to={adminHrefForTab(t.id)}
                        role="menuitem"
                        className={`top-nav__dropdown-item${
                          adminTabAtivo === t.id ? ' is-active' : ''
                        }`}
                      >
                        {t.label}
                      </NavLink>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        </nav>
        <Routes>
          <Route path="/" element={<AvaliacoesList />} />
          <Route path="/nova" element={<AvaliacaoForm />} />
          <Route path="/alterar-senha" element={<AlterarSenha />} />
          <Route path="/avaliacao/:id" element={<AvaliacaoDetail />} />
          {isAdmin && <Route path="/admin" element={<Admin />} />}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </div>
    </>
  )
}
