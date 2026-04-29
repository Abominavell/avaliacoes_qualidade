import { useEffect, useMemo, useState } from 'react'
import { api } from '../../api'

function formatarCpf(cpf) {
  if (!cpf) return ''
  const s = String(cpf).replace(/\D/g, '').padStart(11, '0').slice(-11)
  return `${s.slice(0, 3)}.${s.slice(3, 6)}.${s.slice(6, 9)}-${s.slice(9)}`
}

export default function ResponsaveisTab({ fornecedores, usuarios }) {
  const [fornecedorId, setFornecedorId] = useState('')
  const [gestorId, setGestorId] = useState('')
  const [fiscalId, setFiscalId] = useState('')
  const [responsaveis, setResponsaveis] = useState([])
  const [historico, setHistorico] = useState([])
  const [carregando, setCarregando] = useState(false)
  const [salvando, setSalvando] = useState(false)
  const [flagSalvandoId, setFlagSalvandoId] = useState(null)
  const [erro, setErro] = useState('')
  const [erroLista, setErroLista] = useState('')
  const [sucesso, setSucesso] = useState('')

  const usuariosAtivos = useMemo(
    () => (usuarios || []).filter((u) => u.status === 'ATIVO'),
    [usuarios]
  )

  const carregarResponsaveis = async () => {
    setCarregando(true)
    try {
      const data = await api.getResponsaveis()
      setResponsaveis(Array.isArray(data) ? data : [])
    } catch (e) {
      setErro(e?.message || 'Erro ao carregar responsáveis.')
    } finally {
      setCarregando(false)
    }
  }

  useEffect(() => {
    carregarResponsaveis()
  }, [])

  useEffect(() => {
    if (!fornecedorId) {
      setGestorId('')
      setFiscalId('')
      setHistorico([])
      return
    }
    const atual = responsaveis.find(
      (r) => String(r.fornecedor) === String(fornecedorId)
    )
    setGestorId(atual?.gestor ? String(atual.gestor) : '')
    setFiscalId(atual?.fiscal ? String(atual.fiscal) : '')

    api
      .getHistoricoResponsaveis(fornecedorId)
      .then((data) => setHistorico(Array.isArray(data) ? data : []))
      .catch(() => setHistorico([]))
  }, [fornecedorId, responsaveis])

  const alternarMes = async (linha, checked) => {
    setErroLista('')
    setFlagSalvandoId(linha.id)
    try {
      const atualizado = await api.patchResponsavelMesCorrente(linha.id, checked)
      setResponsaveis((prev) =>
        prev.map((x) =>
          x.id === linha.id ? { ...x, ...atualizado } : x,
        ),
      )
    } catch (e) {
      setErroLista(
        e?.data?.detail || e?.message || 'Não foi possível atualizar.',
      )
    } finally {
      setFlagSalvandoId(null)
    }
  }

  const handleSalvar = async (e) => {
    e.preventDefault()
    setErro('')
    setSucesso('')

    if (!fornecedorId || !gestorId || !fiscalId) {
      setErro('Selecione fornecedor, gestor e fiscal.')
      return
    }

    const existente = responsaveis.find(
      (x) => String(x.fornecedor) === String(fornecedorId),
    )
    // Mantém a flag já definida em "Vínculos atuais"; só default true ao criar vínculo novo.
    const ativoMes = existente?.ativo_avaliacao_mes_corrente ?? true

    setSalvando(true)
    try {
      await api.definirResponsaveis({
        fornecedor: Number(fornecedorId),
        gestor: Number(gestorId),
        fiscal: Number(fiscalId),
        ativo_avaliacao_mes_corrente: ativoMes,
      })
      setSucesso('Responsáveis atualizados com sucesso.')
      await carregarResponsaveis()
    } catch (e) {
      setErro(e?.data?.detail || e?.message || 'Erro ao salvar.')
    } finally {
      setSalvando(false)
    }
  }

  const renderUsuarioOption = (u) => (
    <option key={u.id} value={u.id}>
      {u.nome_completo} · CPF {formatarCpf(u.cpf)} · {u.cargo || '-'} · {u.setor || '-'}
    </option>
  )

  return (
    <div>
      <div className="card">
        <h2 style={{ marginTop: 0 }}>Delegação de responsáveis</h2>
        <p style={{ color: '#555', marginTop: 0 }}>
          Cada fornecedor precisa de <strong>1 gestor</strong> e <strong>1 fiscal</strong>, ambos ativos.
          {' '}Se desejar, pode selecionar a <em>mesma pessoa</em> para os dois papéis.
        </p>

        <form onSubmit={handleSalvar}>
          <div className="form-group">
            <label htmlFor="forn">Fornecedor</label>
            <select
              id="forn"
              value={fornecedorId}
              onChange={(e) => setFornecedorId(e.target.value)}
              required
            >
              <option value="">Selecione um fornecedor</option>
              {fornecedores.map((f) => (
                <option key={f.id} value={f.id}>
                  {f.nome_fantasia} · CNPJ {f.cnpj}
                </option>
              ))}
            </select>
          </div>

          <div className="grid-2">
            <div className="form-group">
              <label htmlFor="gestor">Gestor</label>
              <select
                id="gestor"
                value={gestorId}
                onChange={(e) => setGestorId(e.target.value)}
                required
              >
                <option value="">Selecione o gestor</option>
                {usuariosAtivos.map(renderUsuarioOption)}
              </select>
            </div>
            <div className="form-group">
              <label htmlFor="fiscal">Fiscal</label>
              <select
                id="fiscal"
                value={fiscalId}
                onChange={(e) => setFiscalId(e.target.value)}
                required
              >
                <option value="">Selecione o fiscal</option>
                {usuariosAtivos.map(renderUsuarioOption)}
              </select>
            </div>
          </div>

          {erro && <div className="error">{erro}</div>}
          {sucesso && <div className="success">{sucesso}</div>}

          <button type="submit" className="btn btn-primary" disabled={salvando}>
            {salvando ? 'Salvando...' : 'Salvar responsáveis'}
          </button>
        </form>
      </div>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>Vínculos atuais</h3>
        <p className="muted" style={{ marginTop: 0, marginBottom: '0.75rem', maxWidth: '48rem' }}>
          Indique se cada fornecedor <strong>entra na avaliação neste mês</strong>. Quem estiver desmarcado
          não entra nos lembretes globais enquanto assim estiver; você pode reativar quando for o caso.
        </p>
        {erroLista && <div className="error" style={{ marginBottom: '0.6rem' }}>{erroLista}</div>}
        {carregando ? (
          <div>Carregando...</div>
        ) : responsaveis.length === 0 ? (
          <div style={{ color: '#666' }}>Nenhum vínculo cadastrado.</div>
        ) : (
          <div className="tabela-responsiva">
            <table className="tabela">
              <thead>
                <tr>
                  <th>Fornecedor</th>
                  <th style={{ whiteSpace: 'nowrap' }}>Avaliação no mês</th>
                  <th>Gestor</th>
                  <th>Fiscal</th>
                  <th>Atualizado</th>
                </tr>
              </thead>
              <tbody>
                {responsaveis.map((r) => {
                  const marcado = r.ativo_avaliacao_mes_corrente !== false
                  const ocupado = flagSalvandoId === r.id
                  return (
                    <tr key={r.id}>
                      <td>{r.fornecedor_detalhe?.nome_fantasia}</td>
                      <td>
                        <label
                          style={{
                            display: 'inline-flex',
                            alignItems: 'center',
                            gap: '0.35rem',
                            cursor: ocupado ? 'wait' : 'pointer',
                          }}
                        >
                          <input
                            type="checkbox"
                            checked={marcado}
                            disabled={ocupado}
                            onChange={(e) => alternarMes(r, e.target.checked)}
                            aria-label={`${marcado ? 'Desmarcar' : 'Marcar'} avaliação no mês para ${r.fornecedor_detalhe?.nome_fantasia || 'fornecedor'}`}
                          />
                          <span style={{ fontSize: '0.88rem' }}>
                            {marcado ? 'Sim' : 'Não'}
                          </span>
                        </label>
                      </td>
                      <td>
                        {r.gestor_detalhe?.nome_completo}
                        <div className="muted">{formatarCpf(r.gestor_detalhe?.cpf)}</div>
                      </td>
                      <td>
                        {r.fiscal_detalhe?.nome_completo}
                        <div className="muted">{formatarCpf(r.fiscal_detalhe?.cpf)}</div>
                      </td>
                      <td>{new Date(r.atualizado_em).toLocaleString('pt-BR')}</td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {fornecedorId && (
        <div className="card">
          <h3 style={{ marginTop: 0 }}>Histórico deste fornecedor</h3>
          {historico.length === 0 ? (
            <div style={{ color: '#666' }}>Sem alterações anteriores registradas.</div>
          ) : (
            <ul className="timeline">
              {historico.map((h) => (
                <li key={h.id}>
                  <strong>{new Date(h.alterado_em).toLocaleString('pt-BR')}</strong>
                  {h.alterado_por_username && ` por ${h.alterado_por_username}`}
                  <div className="muted">
                    Gestor: {h.gestor_detalhe?.nome_completo || '—'} · Fiscal: {h.fiscal_detalhe?.nome_completo || '—'}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  )
}
