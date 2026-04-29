import { useEffect, useMemo, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { api } from '../api'
import { ADMIN_TAB_IDS } from './admin/adminTabs'
import DashboardTab from './admin/DashboardTab'
import ResponsaveisTab from './admin/ResponsaveisTab'
import AgendamentosTab from './admin/AgendamentosTab'
import TemplatesTab from './admin/TemplatesTab'
import EnviosTab from './admin/EnviosTab'

export default function Admin() {
  const [searchParams] = useSearchParams()
  const [abaAtiva, setAbaAtiva] = useState(() => {
    const t = new URLSearchParams(window.location.search).get('tab')
    return t && ADMIN_TAB_IDS.has(t) ? t : 'dashboard'
  })
  const [dadosBase, setDadosBase] = useState({
    fornecedores: [],
    usuarios: [],
    templates: [],
  })
  const [loading, setLoading] = useState(true)
  const [erro, setErro] = useState('')

  useEffect(() => {
    const raw = searchParams.get('tab')
    if (raw && ADMIN_TAB_IDS.has(raw)) {
      setAbaAtiva(raw)
    } else if (!raw) {
      setAbaAtiva('dashboard')
    }
  }, [searchParams])

  useEffect(() => {
    let ativo = true
    Promise.all([
      api.getFornecedores(),
      api.getUsuariosSelecao(),
      api.getTemplates(),
    ])
      .then(([fornecedores, usuarios, templates]) => {
        if (!ativo) return
        setDadosBase({
          fornecedores: Array.isArray(fornecedores) ? fornecedores : [],
          usuarios: Array.isArray(usuarios) ? usuarios : [],
          templates: Array.isArray(templates) ? templates : [],
        })
      })
      .catch((e) => ativo && setErro(e?.message || 'Erro ao carregar dados base'))
      .finally(() => ativo && setLoading(false))
    return () => {
      ativo = false
    }
  }, [])

  const recarregarTemplates = async () => {
    const templates = await api.getTemplates()
    setDadosBase((d) => ({ ...d, templates: Array.isArray(templates) ? templates : [] }))
  }

  const aba = useMemo(() => {
    if (loading) return <div className="card">Carregando...</div>
    if (erro) return <div className="card error">Erro: {erro}</div>
    if (abaAtiva === 'dashboard') {
      return <DashboardTab />
    }
    if (abaAtiva === 'responsaveis') {
      return (
        <ResponsaveisTab
          fornecedores={dadosBase.fornecedores}
          usuarios={dadosBase.usuarios}
        />
      )
    }
    if (abaAtiva === 'agendamentos') {
      return <AgendamentosTab templates={dadosBase.templates} />
    }
    if (abaAtiva === 'templates') {
      return (
        <TemplatesTab
          templates={dadosBase.templates}
          onRefresh={recarregarTemplates}
        />
      )
    }
    if (abaAtiva === 'envios') {
      return <EnviosTab fornecedores={dadosBase.fornecedores} />
    }
    return null
  }, [abaAtiva, dadosBase, loading, erro])

  return (
    <div className="admin-pagina">
      <div
        className={
          abaAtiva === 'agendamentos' || abaAtiva === 'dashboard'
            ? 'admin-aba-tela-cheia'
            : undefined
        }
      >
        {aba}
      </div>
    </div>
  )
}
