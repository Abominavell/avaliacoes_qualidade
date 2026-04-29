import { useState, useEffect, useMemo } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'

function formatarDataCurta(isoString) {
  if (!isoString) return '—'

  const soData = /^\d{4}-\d{2}-\d{2}$/.exec(isoString)
  if (soData) {
    const [ano, mes, dia] = isoString.split('-')
    return `${dia}/${mes}/${ano}`
  }

  try {
    const d = new Date(isoString)
    if (isNaN(d.getTime())) return isoString
    const dia = String(d.getDate()).padStart(2, '0')
    const mes = String(d.getMonth() + 1).padStart(2, '0')
    const ano = d.getFullYear()
    return `${dia}/${mes}/${ano}`
  } catch {
    return isoString
  }
}

export default function AvaliacoesList() {
  const [lista, setLista] = useState([])
  const [loading, setLoading] = useState(true)
  const [erro, setErro] = useState('')
  const [busca, setBusca] = useState('')
  const [filtroStatus, setFiltroStatus] = useState('TODOS')
  const [ordenacao, setOrdenacao] = useState('RECENTES')

  useEffect(() => {
    api.getAvaliacoes()
      .then(setLista)
      .catch((e) => {
        const msg = e.status === 404
          ? 'API não encontrada (404). Verifique se o servidor Django está rodando: python manage.py runserver'
          : e.message
        setErro(msg)
      })
      .finally(() => setLoading(false))
  }, [])

  const resumo = useMemo(() => {
    const base = { TODOS: lista.length, PENDENTE: 0, APROVADO: 0, REPROVADO: 0 }
    for (const av of lista) {
      const s = String(av.status || '').toUpperCase()
      if (s in base) base[s] += 1
    }
    return base
  }, [lista])

  const listaFiltrada = useMemo(() => {
    const termo = busca.trim().toLowerCase()
    let items = [...lista]

    if (filtroStatus !== 'TODOS') {
      items = items.filter((av) => String(av.status || '').toUpperCase() === filtroStatus)
    }

    if (termo) {
      items = items.filter((av) => {
        const fornecedor = String(av.fornecedor_nome || '').toLowerCase()
        const contrato = String(av.contrato_nome || '').toLowerCase()
        const status = String(av.status || '').toLowerCase()
        const periodo = `${formatarDataCurta(av.periodo_inicio)} ${formatarDataCurta(av.periodo_fim)}`.toLowerCase()

        return (
          fornecedor.includes(termo) ||
          contrato.includes(termo) ||
          status.includes(termo) ||
          periodo.includes(termo)
        )
      })
    }

    const ts = (v) => {
      const t = new Date(v || '').getTime()
      return Number.isNaN(t) ? 0 : t
    }

    items.sort((a, b) => {
      if (ordenacao === 'ANTIGAS') return ts(a.data_criacao) - ts(b.data_criacao)
      if (ordenacao === 'FORNECEDOR_AZ') {
        return String(a.fornecedor_nome || '').localeCompare(String(b.fornecedor_nome || ''), 'pt-BR')
      }
      if (ordenacao === 'STATUS_AZ') {
        return String(a.status || '').localeCompare(String(b.status || ''), 'pt-BR')
      }
      return ts(b.data_criacao) - ts(a.data_criacao)
    })

    return items
  }, [lista, busca, filtroStatus, ordenacao])

  if (loading) return <div className="card">Carregando avaliações...</div>
  if (erro) return <div className="card error">Erro: {erro}</div>

  return (
    <>
      <h1>Avaliações</h1>

      <div className="grid-2" style={{ marginBottom: '1rem' }}>
        <div className="card" style={{ marginBottom: 0 }}>
          <div style={{ fontSize: '0.85rem', color: '#666' }}>Total de avaliações</div>
          <div style={{ fontSize: '1.35rem', fontWeight: 700 }}>{resumo.TODOS}</div>
        </div>
        <div className="card" style={{ marginBottom: 0 }}>
          <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
            <span className="badge badge-pendente">Pendente: {resumo.PENDENTE}</span>
            <span className="badge badge-aprovado">Aprovado: {resumo.APROVADO}</span>
            <span className="badge badge-reprovado">Reprovado: {resumo.REPROVADO}</span>
          </div>
        </div>
      </div>

      <div className="card" style={{ marginBottom: '1rem' }}>
        <div className="grid-2">
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label htmlFor="busca-avaliacoes">Buscar avaliações</label>
            <input
              id="busca-avaliacoes"
              type="text"
              value={busca}
              onChange={(e) => setBusca(e.target.value)}
              placeholder="Fornecedor, contrato, status ou período..."
            />
          </div>
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label htmlFor="ordenacao-avaliacoes">Ordenar por</label>
            <select
              id="ordenacao-avaliacoes"
              value={ordenacao}
              onChange={(e) => setOrdenacao(e.target.value)}
            >
              <option value="RECENTES">Mais recentes</option>
              <option value="ANTIGAS">Mais antigas</option>
              <option value="FORNECEDOR_AZ">Fornecedor (A-Z)</option>
              <option value="STATUS_AZ">Status (A-Z)</option>
            </select>
          </div>
        </div>

        <div style={{ marginTop: '0.75rem', display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
          {['TODOS', 'PENDENTE', 'APROVADO', 'REPROVADO'].map((s) => (
            <button
              key={s}
              type="button"
              className={`btn ${filtroStatus === s ? 'btn-primary' : 'btn-secondary'}`}
              onClick={() => setFiltroStatus(s)}
              style={{ padding: '0.35rem 0.7rem', fontSize: '0.82rem' }}
            >
              {s}
            </button>
          ))}
        </div>
      </div>

      {listaFiltrada.length === 0 ? (
        <div className="card">Nenhuma avaliação encontrada.</div>
      ) : (
        <ul style={{ listStyle: 'none', padding: 0 }}>
          {listaFiltrada.map((av) => (
            <li key={av.id} className="card avaliacao-card">
              <div className="avaliacao-card__header">
                <div className="avaliacao-card__title">
                  <Link to={`/avaliacao/${av.id}`} className="avaliacao-card__link">
                    {av.fornecedor_nome || `Fornecedor #${av.fornecedor}`} – {av.contrato_nome || `Contrato #${av.contrato}`}
                  </Link>
                  <span className={`badge badge-${(av.status || '').toLowerCase()} avaliacao-card__status`}>
                    {av.status}
                  </span>
                </div>
                <div className="avaliacao-card__actions">
                  <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={() =>
                      api.downloadRelatorioAvaliacao(av.id).catch((e) => {
                        alert(e.message || 'Erro ao gerar PDF')
                      })
                    }
                  >
                    PDF
                  </button>
                  <Link to={`/avaliacao/${av.id}`} className="btn btn-primary">Ver</Link>
                </div>
              </div>
              <div className="avaliacao-card__periodo">
                Período: {formatarDataCurta(av.periodo_inicio)} a {formatarDataCurta(av.periodo_fim)}
              </div>
            </li>
          ))}
        </ul>
      )}
    </>
  )
}
