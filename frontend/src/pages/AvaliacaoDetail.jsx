import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { api } from '../api'

const NOTA_LABELS = { 0: 'Péssimo - 0%', 25: 'Ruim - 25%', 50: 'Bom - 50%', 100: 'Ótimo - 100%' }
const STATUS_BADGE = { PENDENTE: 'badge-pendente', APROVADO: 'badge-aprovado', REPROVADO: 'badge-reprovado' }

const PESOS_CT81 = {
  ct81_a1: 7,
  ct81_a2: 7,
  ct81_a3: 5,
  ct81_b1: 3,
  ct81_b2: 3,
  ct81_c1: 1,
}
const CAMPOS_CT81 = [
  {
    key: 'ct81_a1',
    label:
      'CT81. A1 - Atendimento às condições estabelecidas no contrato: Conformidade do Objeto',
  },
  {
    key: 'ct81_a2',
    label:
      'CT81. A2 - Atendimento às condições estabelecidas no contrato: Pontualidade na prestação do objeto contratado',
  },
  {
    key: 'ct81_a3',
    label:
      'CT81. A3 - Atendimento às condições estabelecidas no contrato: Conformidade com as documentações exigidas',
  },
  {
    key: 'ct81_b1',
    label: 'CT81. B1 - Comunicação: Clareza nas informações prestadas',
  },
  {
    key: 'ct81_b2',
    label: 'CT81. B2 - Comunicação: Disponibilidade para atender dúvidas e reclamações',
  },
  {
    key: 'ct81_c1',
    label:
      'CT81. C1 - Presteza: Prontidão e à disposição para agir rapidamente e de maneira eficaz',
  },
]

function formatarData(isoString) {
  if (!isoString) return '—'
  try {
    const d = new Date(isoString)
    if (isNaN(d.getTime())) return isoString
    const dia = String(d.getDate()).padStart(2, '0')
    const mes = String(d.getMonth() + 1).padStart(2, '0')
    const ano = d.getFullYear()
    const h = String(d.getHours()).padStart(2, '0')
    const min = String(d.getMinutes()).padStart(2, '0')
    return `${dia}/${mes}/${ano} às ${h}:${min}`
  } catch {
    return isoString
  }
}

function formatarDataCurta(isoString) {
  if (!isoString) return '—'

  // Caso comum: DateField do Django vem como 'YYYY-MM-DD'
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

export default function AvaliacaoDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [av, setAv] = useState(null)
  const [loading, setLoading] = useState(true)
  const [erro, setErro] = useState('')
  const [acao, setAcao] = useState(null)

  useEffect(() => {
    api
      .getAvaliacao(id)
      .then((avaliacao) => setAv(avaliacao))
      .catch((e) => setErro(e.message))
      .finally(() => setLoading(false))
  }, [id])

  async function handleAprovarReprovar(status) {
    setAcao(status)
    setErro('')
    try {
      await api.aprovarReprovar(id, status)
      // Recarrega a avaliação completa para refletir status e data de validação
      const atualizada = await api.getAvaliacao(id)
      setAv(atualizada)
    } catch (err) {
      setErro(err.message || (err.data?.erro || 'Erro ao atualizar'))
    } finally {
      setAcao(null)
    }
  }

  if (loading) return <div className="card">Carregando...</div>
  if (erro && !av) return <div className="card error">Erro: {erro}</div>
  if (!av) return null

  // A regra de "quem pode validar" vem pronta do backend (`pode_validar`),
  // que contempla ADMIN, perfil legado "gestor" e o usuário vinculado como
  // gestor do fornecedor em FornecedorResponsavel. Usamos isso como fonte
  // única da verdade para evitar divergências entre UI e API.
  const podeValidar = Boolean(av.pode_validar) && av.status === 'PENDENTE'

  return (
    <div className="card card-detail">
      <div className="detail-header">
        <h1 className="detail-titulo">Avaliação #{av.id}</h1>
        <span className={`badge ${STATUS_BADGE[av.status] || 'badge-pendente'}`}>
          {av.status}
        </span>
      </div>

      <section className="detail-section">
        <h2 className="detail-section__titulo">Dados gerais</h2>
        <dl className="detail-lista">
          <div className="detail-lista__item">
            <dt>Fornecedor</dt>
            <dd>{av.fornecedor_nome || `#${av.fornecedor}`}</dd>
          </div>
          <div className="detail-lista__item">
            <dt>Contrato</dt>
            <dd>{av.contrato_nome || `#${av.contrato}`}</dd>
          </div>
          <div className="detail-lista__item">
            <dt>Fiscal do contrato</dt>
            <dd>{av.fiscal_contrato}</dd>
          </div>
          <div className="detail-lista__item">
            <dt>Período</dt>
            <dd>{formatarDataCurta(av.periodo_inicio)} a {formatarDataCurta(av.periodo_fim)}</dd>
          </div>
          <div className="detail-lista__item">
            <dt>Data de criação</dt>
            <dd>{formatarData(av.data_criacao)}</dd>
          </div>
          {av.data_validacao && (
            <div className="detail-lista__item">
              <dt>Data de validação</dt>
              <dd>{formatarData(av.data_validacao)}</dd>
            </div>
          )}
        </dl>
      </section>

      <section className="detail-section">
        <h2 className="detail-section__titulo">Notas CT81</h2>
        <div className="detail-notas">
          {CAMPOS_CT81.map(({ key, label }) => (
            <div key={key} className="detail-nota">
              <span className="detail-nota__label">{label}</span>
              <span className="detail-nota__valor">
                {(() => {
                  const nota = av[key] ?? 0
                  const peso = PESOS_CT81[key] ?? 1
                  const resultado = nota * peso
                  const labelNota = NOTA_LABELS[nota] ?? nota
                  return `${resultado} (${labelNota})`
                })()}
              </span>
            </div>
          ))}
        </div>
      </section>

      <section className="detail-section">
        <h2 className="detail-section__titulo">Resultado da avaliação</h2>
        <dl className="detail-lista">
          <div className="detail-lista__item">
            <dt>Pontuação total</dt>
            <dd>{av.pontuacao_total ?? '—'} pts</dd>
          </div>
          <div className="detail-lista__item">
            <dt>Classificação</dt>
            <dd><span className={`badge badge-classificacao badge-classificacao--${(av.classificacao || '').toLowerCase().replace(/\s+/g, '-')}`}>{av.classificacao ?? '—'}</span></dd>
          </div>
        </dl>
      </section>
      {av.observacoes && (
        <section className="detail-section">
          <h2 className="detail-section__titulo">Observações</h2>
          <div className="detail-observacoes">{av.observacoes}</div>
        </section>
      )}

      {podeValidar && (
        <section className="detail-section detail-section--acao">
          <h2 className="detail-section__titulo">Validação (gestor)</h2>
          {erro && <div className="error">{erro}</div>}
          <div className="flex">
            <button
              type="button"
              className="btn btn-success"
              disabled={acao !== null}
              onClick={() => handleAprovarReprovar('APROVADO')}
            >
              {acao === 'APROVADO' ? 'Aprovando...' : 'Aprovar'}
            </button>
            <button
              type="button"
              className="btn btn-danger"
              disabled={acao !== null}
              onClick={() => handleAprovarReprovar('REPROVADO')}
            >
              {acao === 'REPROVADO' ? 'Reprovando...' : 'Reprovar'}
            </button>
          </div>
        </section>
      )}

      <div className="detail-footer">
        <button
          type="button"
          className="btn btn-secondary"
          onClick={() =>
            api.downloadRelatorioAvaliacao(id).catch((e) => {
              alert(e.message || 'Erro ao gerar PDF')
            })
          }
          style={{ marginRight: '0.5rem' }}
        >
          Exportar PDF
        </button>
        <button type="button" className="btn btn-secondary" onClick={() => navigate('/')}>
          Voltar
        </button>
      </div>
    </div>
  )
}
