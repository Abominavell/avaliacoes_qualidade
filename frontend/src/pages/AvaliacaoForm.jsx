import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api'

const NOTA_OPCOES = [
  { value: 0, label: 'Péssimo - 0%' },
  { value: 25, label: 'Ruim - 25%' },
  { value: 50, label: 'Bom - 50%' },
  { value: 100, label: 'Ótimo - 100%' },
]

const PERGUNTAS_CT81 = [
  {
    field: 'ct81_a1',
    label:
      'CT81. A1 - Atendimento às condições estabelecidas no contrato: Conformidade do Objeto',
  },
  {
    field: 'ct81_a2',
    label:
      'CT81. A2 - Atendimento às condições estabelecidas no contrato: Pontualidade na prestação do objeto contratado',
  },
  {
    field: 'ct81_a3',
    label:
      'CT81. A3 - Atendimento às condições estabelecidas no contrato: Conformidade com as documentações exigidas',
  },
  {
    field: 'ct81_b1',
    label: 'CT81. B1 - Comunicação: Clareza nas informações prestadas',
  },
  {
    field: 'ct81_b2',
    label: 'CT81. B2 - Comunicação: Disponibilidade para atender dúvidas e reclamações',
  },
  {
    field: 'ct81_c1',
    label:
      'CT81. C1 - Presteza: Prontidão e à disposição para agir rapidamente e de maneira eficaz',
  },
]

export default function AvaliacaoForm() {
  const navigate = useNavigate()
  const [fornecedores, setFornecedores] = useState([])
  const [contratos, setContratos] = useState([])
  const [loading, setLoading] = useState(true)
  const [erro, setErro] = useState('')
  const [enviando, setEnviando] = useState(false)

  const [form, setForm] = useState({
    fornecedor: '',
    contrato: '',
    fiscal_contrato: '',
    periodo_inicio: '',
    periodo_fim: '',
    ct81_a1: 50,
    ct81_a2: 50,
    ct81_a3: 50,
    ct81_b1: 50,
    ct81_b2: 50,
    ct81_c1: 50,
    observacoes: '',
  })

  useEffect(() => {
    // Só o FISCAL delegado pode criar avaliações — por isso pedimos ao
    // backend apenas os fornecedores onde o usuário atual está vinculado
    // como fiscal (ADMIN recebe todos).
    Promise.all([api.getFornecedores({ papel: 'fiscal' }), api.getContratos()])
      .then(([forn, cont]) => {
        setFornecedores(forn)
        setContratos(cont)
        if (forn.length) setForm((f) => ({ ...f, fornecedor: String(forn[0].id) }))
        if (cont.length) setForm((f) => ({ ...f, contrato: String(cont[0].id) }))
      })
      .catch((e) => setErro(e.message))
      .finally(() => setLoading(false))

    // Preencher automaticamente o fiscal do contrato com o usuário logado
    try {
      const raw = localStorage.getItem('user')
      if (raw) {
        const user = JSON.parse(raw)
        const nome = user?.perfil?.nome_completo || user?.username || ''
        if (nome) {
          setForm((f) => ({ ...f, fiscal_contrato: nome }))
          return
        }
      }
    } catch {
      // ignora erro de parse e tenta buscar da API
    }

    api
      .getMe()
      .then((user) => {
        localStorage.setItem('user', JSON.stringify(user))
        const nome =
          user?.nome_completo || user?.perfil?.nome_completo || user?.username || ''
        if (nome) {
          setForm((f) => ({ ...f, fiscal_contrato: nome }))
        }
      })
      .catch(() => {
        // se não conseguir buscar o usuário, o campo permanece editável
      })
  }, [])

  const handleChange = (field, value) => {
    setForm((f) => ({ ...f, [field]: value }))
  }

  function handleFormKeyDown(e) {
    // Garante criação apenas pelo botão "Criar avaliação".
    if (e.key === 'Enter' && e.target.tagName !== 'TEXTAREA') {
      e.preventDefault()
    }
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setErro('')
    setEnviando(true)
    const payload = {
      fornecedor: Number(form.fornecedor),
      contrato: Number(form.contrato),
      fiscal_contrato: form.fiscal_contrato,
      periodo_inicio: form.periodo_inicio,
      periodo_fim: form.periodo_fim,
      ct81_a1: Number(form.ct81_a1),
      ct81_a2: Number(form.ct81_a2),
      ct81_a3: Number(form.ct81_a3),
      ct81_b1: Number(form.ct81_b1),
      ct81_b2: Number(form.ct81_b2),
      ct81_c1: Number(form.ct81_c1),
      observacoes: form.observacoes || undefined,
    }
    try {
      const created = await api.createAvaliacao(payload)
      navigate(`/avaliacao/${created.id}`)
    } catch (err) {
      setErro(err.message || (err.data && JSON.stringify(err.data)))
    } finally {
      setEnviando(false)
    }
  }

  if (loading) return <div className="card">Carregando...</div>

  if (!fornecedores.length) {
    return (
      <div className="card">
        <h1>Nova avaliação</h1>
        <p style={{ color: '#555' }}>
          Você ainda não está delegado(a) como <strong>fiscal</strong> de nenhum
          fornecedor. Somente fiscais podem registrar avaliações.
        </p>
        <p style={{ color: '#555' }}>
          Peça a um administrador para delegá-lo(a) como fiscal na tela de
          <strong> Administração → Responsáveis</strong>.
        </p>
        <div className="flex" style={{ marginTop: '1rem' }}>
          <button type="button" className="btn btn-secondary" onClick={() => navigate('/')}>
            Voltar
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="card">
      <h1>Nova avaliação</h1>
      {erro && <div className="error">{erro}</div>}
      <form onSubmit={handleSubmit} onKeyDown={handleFormKeyDown}>
        <div className="grid-2">
          <div className="form-group">
            <label>Fornecedor *</label>
            <select
              value={form.fornecedor}
              onChange={(e) => handleChange('fornecedor', e.target.value)}
              required
            >
              <option value="">Selecione</option>
              {fornecedores.map((f) => (
                <option key={f.id} value={f.id}>
                  {f.nome_fantasia}
                </option>
              ))}
            </select>
          </div>
          <div className="form-group">
            <label>Contrato *</label>
            <select
              value={form.contrato}
              onChange={(e) => handleChange('contrato', e.target.value)}
              required
            >
              <option value="">Selecione</option>
              {contratos.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.codigo_contrato} – {c.nome_contrato}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="form-group">
          <label>Fiscal do contrato *</label>
          <input
            type="text"
            value={form.fiscal_contrato}
            readOnly
            required
          />
        </div>

        <div className="grid-2">
          <div className="form-group">
            <label>Período início *</label>
            <input
              type="date"
              value={form.periodo_inicio}
              onChange={(e) => handleChange('periodo_inicio', e.target.value)}
              required
            />
          </div>
          <div className="form-group">
            <label>Período fim *</label>
            <input
              type="date"
              value={form.periodo_fim}
              onChange={(e) => handleChange('periodo_fim', e.target.value)}
              required
            />
          </div>
        </div>

        <section className="form-section">
          <h3 className="form-section__titulo">CT81 - Avaliação do fornecedor</h3>
          <p className="form-section__descricao">
            Atribua uma nota para cada critério, considerando o desempenho do fornecedor no período avaliado.
          </p>
          <div className="form-grid-perguntas">
            {PERGUNTAS_CT81.map(({ field, label }) => (
              <>
                <div key={`${field}-label`} className="form-grid-perguntas__pergunta">
                  {label}
                </div>
                <div key={field} className="form-group">
                  <label>Nota</label>
                  <select
                    value={form[field]}
                    onChange={(e) => handleChange(field, e.target.value)}
                  >
                    {NOTA_OPCOES.map((o) => (
                      <option key={o.value} value={o.value}>
                        {o.label}
                      </option>
                    ))}
                  </select>
                </div>
              </>
            ))}
          </div>
        </section>

        <div className="form-group">
          <label>Observações</label>
          <textarea
            value={form.observacoes}
            onChange={(e) => handleChange('observacoes', e.target.value)}
          />
        </div>

        <div className="flex" style={{ marginTop: '1rem' }}>
          <button type="submit" className="btn btn-primary" disabled={enviando}>
            {enviando ? 'Salvando...' : 'Criar avaliação'}
          </button>
          <button type="button" className="btn btn-secondary" onClick={() => navigate('/')}>
            Cancelar
          </button>
        </div>
      </form>
    </div>
  )
}
