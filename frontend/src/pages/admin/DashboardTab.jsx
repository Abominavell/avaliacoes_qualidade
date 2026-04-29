import { useCallback, useEffect, useMemo, useState } from 'react'
import {
  BadgeCheck,
  BarChart3,
  ClipboardList,
  Gauge,
  Goal,
  LayoutDashboard,
  Percent,
  PieChart as PieChartLucide,
  Presentation,
  RefreshCw,
  TrendingUp,
  UserCheck,
  UserMinus,
} from 'lucide-react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { api } from '../../api'

const MESES = [
  { v: 1, nome: 'Janeiro' },
  { v: 2, nome: 'Fevereiro' },
  { v: 3, nome: 'Março' },
  { v: 4, nome: 'Abril' },
  { v: 5, nome: 'Maio' },
  { v: 6, nome: 'Junho' },
  { v: 7, nome: 'Julho' },
  { v: 8, nome: 'Agosto' },
  { v: 9, nome: 'Setembro' },
  { v: 10, nome: 'Outubro' },
  { v: 11, nome: 'Novembro' },
  { v: 12, nome: 'Dezembro' },
]

const COR_VERDE = '#2e7d32'
const COR_VERDE_CLARO = '#66bb6a'
const COR_CINZA = '#bdbdbd'
const COR_VERM = '#e57373'
/** Ordem: Insatisfatório … Excelente */
const CORES_CLASSIFICACAO = ['#c62828', '#f9a825', '#43a047', '#1b5e20']

function fmtPct(n) {
  const x = typeof n === 'number' ? n : Number(n)
  return `${Number.isFinite(x) ? x.toFixed(1) : '0'}%`
}

function fmtInt(n) {
  const x = typeof n === 'number' ? n : Number(n)
  return Number.isFinite(x) ? String(Math.round(x)) : '0'
}

/** Caixa alta (pt-BR): rótulos Recharts SVG e texto auxiliar quando o CSS não alcança. */
function caixaAlta(v) {
  if (v == null) return ''
  return String(v).toLocaleUpperCase('pt-BR')
}

function DashboardSkeleton() {
  return (
    <div className="dashboard-skeleton" aria-busy="true" aria-label="Carregando indicadores">
      <div className="dashboard-skeleton__toolbar" />
      <div className="dashboard-skeleton__kpis">
        {[1, 2, 3, 4, 5, 6].map((k) => (
          <div key={k} className="dashboard-skeleton__card" />
        ))}
      </div>
      <div className="dashboard-skeleton__charts">
        <div className="dashboard-skeleton__wide" />
      </div>
    </div>
  )
}

function KpiCard({ icon: Icon, label, value, children, variant }) {
  return (
    <div className={`dashboard-kpi-card${variant ? ` dashboard-kpi-card--${variant}` : ''}`}>
      <div className="dashboard-kpi-card__head">
        {Icon ? (
          <span className="dashboard-kpi-card__ico" aria-hidden>
            <Icon size={18} strokeWidth={2} />
          </span>
        ) : null}
        <div className="dashboard-kpi-card__label">{label}</div>
      </div>
      <div className="dashboard-kpi-card__value">{value}</div>
      {children}
    </div>
  )
}

export default function DashboardTab() {
  const [payload, setPayload] = useState(null)
  const [loading, setLoading] = useState(true)
  const [erro, setErro] = useState('')
  /** null = período total; número = ano aplicado nos filtros pendentes */
  const [anoSelecao, setAnoSelecao] = useState(null)
  const [mesesSelecao, setMesesSelecao] = useState([])
  /** Filtros efetivamente usados na última busca */
  const [anoAplicado, setAnoAplicado] = useState(null)
  const [mesesAplicados, setMesesAplicados] = useState([])

  const carregar = useCallback(async () => {
    setErro('')
    setLoading(true)
    try {
      const ano =
        anoAplicado !== null && anoAplicado !== undefined && anoAplicado !== ''
          ? Number(anoAplicado)
          : undefined
      const meses =
        Array.isArray(mesesAplicados) && mesesAplicados.length ? mesesAplicados : undefined
      const params = {}
      if (ano !== undefined && Number.isFinite(ano)) params.ano = ano
      if (meses) params.meses = meses

      const data = await api.getDashboard(params)
      setPayload(data)
      const f = data?.filtros
      if (f?.periodo_total) {
        setAnoSelecao(null)
        setMesesSelecao([])
      } else if (f) {
        setAnoSelecao(f.ano != null && f.ano !== undefined ? Number(f.ano) : null)
        setMesesSelecao(Array.isArray(f.meses) ? [...f.meses] : [])
      }
    } catch (e) {
      setErro(e?.message || 'Não foi possível carregar o dashboard.')
      setPayload(null)
    } finally {
      setLoading(false)
    }
  }, [anoAplicado, mesesAplicados])

  useEffect(() => {
    carregar()
  }, [carregar])

  const alternarMes = (mv) => {
    setMesesSelecao((prev) =>
      prev.includes(mv) ? prev.filter((x) => x !== mv) : [...prev, mv].sort((a, b) => a - b),
    )
  }

  const aplicarFiltros = () => {
    if (anoSelecao === null || anoSelecao === '') {
      setAnoAplicado(null)
      setMesesAplicados([])
      return
    }
    setAnoAplicado(Number(anoSelecao))
    setMesesAplicados(mesesSelecao.length ? [...mesesSelecao] : [])
  }

  const usarPeriodoTotal = () => {
    setAnoSelecao(null)
    setMesesSelecao([])
    setAnoAplicado(null)
    setMesesAplicados([])
  }

  const anosOptions = useMemo(() => payload?.anos_disponiveis || [], [payload])

  const anosListaSelect = useMemo(() => {
    const cur = new Date().getFullYear()
    const conj = new Set([
      ...(Array.isArray(anosOptions) ? anosOptions : []),
      cur + 1,
      cur,
      cur - 1,
      cur - 2,
      cur - 3,
      cur - 4,
      cur - 5,
      cur - 6,
      cur - 7,
      cur - 8,
    ])
    return [...conj].sort((a, b) => a - b)
  }, [anosOptions])

  const totais = payload?.totais
  const pizza = payload?.graficos?.pizza_avaliados || []
  const barras = payload?.graficos?.barra_meta || []
  const barrasClassificacao = payload?.graficos?.barra_classificacao || []
  const porClassificacao = payload?.totais?.por_classificacao || []
  const linha = payload?.graficos?.linha_mensal || []
  const descricao = payload?.filtros?.descricao_periodo || ''

  const pieColors = useMemo(() => [COR_VERDE, COR_CINZA], [])
  const barColors = useMemo(() => [COR_VERDE_CLARO, COR_VERM], [])

  const filtrosPendentes = useMemo(() => {
    if (loading || !payload) return false
    const pendenteAno = (anoSelecao ?? null) !== (anoAplicado ?? null)
    const a = [...mesesSelecao].sort((x, y) => x - y).join('|')
    const b = [...(mesesAplicados || [])].sort((x, y) => x - y).join('|')
    return pendenteAno || a !== b
  }, [loading, payload, anoSelecao, anoAplicado, mesesSelecao, mesesAplicados])

  if (loading && !payload) {
    return (
      <div className="dashboard-page">
        <DashboardSkeleton />
      </div>
    )
  }

  return (
    <div className="dashboard-page">
      <h1 className="sr-only">Dashboard de indicadores de avaliações</h1>

      <section className="card dashboard-filters dashboard-card--elevated" aria-labelledby="dashboard-filters-heading">
        <div className="dashboard-filters__head">
          <h2 className="dashboard-panel-title" id="dashboard-filters-heading">
            <Gauge size={22} strokeWidth={2} aria-hidden />
            Período e filtros
          </h2>
          {filtrosPendentes ? (
            <span className="dashboard-filters__pending-badge" role="status">
              Alterações não aplicadas — clique em Aplicar filtros
            </span>
          ) : null}
        </div>
        <p className="dashboard-filters__intro">
          Escolha <strong>período total</strong>, um <strong>ano</strong> (opcionalmente meses específicos) e confirme com{' '}
          <strong>Aplicar filtros</strong>.
        </p>

        <div className="dashboard-filters__row">
          <div className="dashboard-filters__campo">
            <label htmlFor="dash-anos">Ano</label>
            <select
              id="dash-anos"
              value={anoSelecao === null || anoSelecao === '' ? '' : String(anoSelecao)}
              onChange={(e) => {
                const raw = e.target.value
                if (!raw) {
                  setAnoSelecao(null)
                  setMesesSelecao([])
                  return
                }
                setAnoSelecao(Number(raw))
              }}
            >
              <option value="">Todos (período total)</option>
              {anosListaSelect.map((y) => (
                <option key={y} value={String(y)}>
                  {y}
                </option>
              ))}
            </select>
          </div>
          <div className="dashboard-filters__acoes" role="group" aria-label="Ações dos filtros">
            <button
              type="button"
              className="btn btn-primary dashboard-btn-with-icon"
              onClick={aplicarFiltros}
              disabled={loading}
              title="Recarregar dados com o ano e meses selecionados"
            >
              <RefreshCw size={17} strokeWidth={2} className={loading ? 'dashboard-icon-spin' : ''} />
              Aplicar filtros
            </button>
            <button
              type="button"
              className="btn btn-secondary dashboard-btn-with-icon"
              onClick={usarPeriodoTotal}
              disabled={loading}
            >
              Período total
            </button>
          </div>
        </div>

        {anoSelecao !== null && anoSelecao !== '' ? (
          <div className="dashboard-meses">
            <span className="dashboard-meses__label">Meses (opcional)</span>
            <div className="dashboard-meses__grid" role="group" aria-label="Filtrar por meses">
              {MESES.map(({ v, nome }) => (
                <label
                  key={v}
                  className={`dashboard-meses__pill${mesesSelecao.includes(v) ? ' dashboard-meses__pill--on' : ''}`}
                >
                  <input
                    type="checkbox"
                    className="dashboard-meses__input"
                    checked={mesesSelecao.includes(v)}
                    onChange={() => alternarMes(v)}
                  />
                  <span>{nome}</span>
                </label>
              ))}
            </div>
            <p className="dashboard-meses__hint">
              Sem marcar meses, conta o <strong>ano inteiro</strong>. Marque um ou mais meses para restringir.
            </p>
          </div>
        ) : null}

        {descricao ? (
          <div className="dashboard-filter-foot">
            <span className="dashboard-filter-foot__label">
              <TrendingUp size={16} strokeWidth={2} aria-hidden />
              Período aplicado
            </span>
            <span className="dashboard-chip">{descricao}</span>
          </div>
        ) : null}

        {erro ? (
          <div className="dashboard-erro" role="alert">
            {erro}
          </div>
        ) : null}
      </section>

      {loading && payload ? (
        <div className="dashboard-refresh-banner" role="status" aria-live="polite">
          <RefreshCw size={16} className="dashboard-icon-spin" aria-hidden />
          Atualizando dados…
        </div>
      ) : null}

      {totais ? (
        <>
          <div className="dashboard-section-head">
            <h2 className="dashboard-section-head__title">
              <LayoutDashboard size={22} strokeWidth={2} aria-hidden />
              Indicadores
            </h2>
            <p className="dashboard-section-head__sub">Resumo numérico do período filtrado</p>
          </div>
          <section className="dashboard-kpis" aria-label="Indicadores">
            <KpiCard icon={UserMinus} label="Elegíveis não avaliados no período" value={fmtInt(totais.fornecedores_ativos_nao_avaliados)}>
              <p className="dashboard-kpi-card__hint">
                Vínculo ativo no mês, sem avaliação registrada neste período
              </p>
            </KpiCard>
            <KpiCard icon={ClipboardList} label="Total de avaliações" value={fmtInt(totais.total_avaliacoes)}>
              <p className="dashboard-kpi-card__hint">Aprovadas no período (data de criação)</p>
            </KpiCard>
            <KpiCard
              icon={UserCheck}
              label="Elegíveis avaliados / total elegível"
              value={`${fmtInt(totais.fornecedores_avaliados_no_periodo)} / ${fmtInt(totais.fornecedores_ativos)}`}
            >
              <p className="dashboard-kpi-card__meta">
                {fmtPct(totais.percentual_fornecedores_avaliados)} com vínculo (mês ativo)
              </p>
            </KpiCard>
            <KpiCard icon={Percent} label="Taxa de satisfação" value={fmtPct(totais.taxa_satisfacao_percentual)}>
              <p className="dashboard-kpi-card__hint">
                Média CT‑81:{' '}
                <strong>
                  {totais.media_pontos_ct81 != null && totais.media_pontos_ct81 !== undefined
                    ? Number(totais.media_pontos_ct81).toLocaleString('pt-BR', {
                        maximumFractionDigits: 2,
                      })
                    : '—'}
                </strong>{' '}
                pts (÷ 2600)
              </p>
            </KpiCard>
            <KpiCard icon={Goal} label="Meta de satisfação" value={fmtPct(totais.meta_satisfacao_percentual)} variant="muted">
              <p className="dashboard-kpi-card__hint">Referência por avaliação (% da nota máxima)</p>
            </KpiCard>
            <KpiCard icon={BadgeCheck} label="Acima da meta (≥75%)" value={fmtInt(totais.avaliacoes_acima_meta)}>
              <p className="dashboard-kpi-card__meta">
                {fmtPct(totais.percentual_avaliacoes_acima_meta)} do total de avaliações
              </p>
            </KpiCard>
          </section>

          {porClassificacao.length > 0 ? (
            <section className="dashboard-classificacao-bloco" aria-label="Classificação">
              <div className="dashboard-section-head dashboard-section-head--tight">
                <h2 className="dashboard-section-head__title">
                  <BarChart3 size={22} strokeWidth={2} aria-hidden />
                  Classificação
                </h2>
                <p className="dashboard-section-head__sub">
                  Distribuição por faixa da pontuação.
                </p>
              </div>
              <div className="card dashboard-chart-card dashboard-chart-card--wide dashboard-card--elevated">
                <p className="dashboard-classificacao-intro">
                  Compare a tabela ao gráfico ao lado; os totais batem com as avaliações do período.
                </p>
                <div className="dashboard-classificacao-duo">
                  <table className="dashboard-table-classif">
                    <thead>
                      <tr>
                        <th scope="col">Classificação</th>
                        <th scope="col" className="dashboard-table-classif__num">
                          Qtd.
                        </th>
                      </tr>
                    </thead>
                    <tbody>
                      {porClassificacao.map((row) => (
                        <tr key={row.chave}>
                          <td>{row.label}</td>
                          <td className="dashboard-table-classif__num">{fmtInt(row.quantidade)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  <div className="dashboard-classificacao-chart-wrap">
                    {totais.total_avaliacoes > 0 && barrasClassificacao.some((x) => x.value > 0) ? (
                      <ResponsiveContainer
                        width="100%"
                        height={Math.min(420, Math.max(220, barrasClassificacao.length * 44))}
                      >
                        <BarChart
                          layout="vertical"
                          data={barrasClassificacao}
                          margin={{ left: 8, right: 24, top: 8, bottom: 8 }}
                        >
                          <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#eee" />
                          <XAxis type="number" allowDecimals={false} />
                          <YAxis
                            type="category"
                            dataKey="name"
                            width={168}
                            tick={{ fontSize: 11 }}
                            interval={0}
                            tickFormatter={caixaAlta}
                          />
                          <Tooltip
                            formatter={(v) => [fmtInt(v), caixaAlta('Avaliações')]}
                            labelFormatter={(label) => caixaAlta(label)}
                          />
                          <Bar dataKey="value" radius={[0, 4, 4, 0]}>
                            {barrasClassificacao.map((_, i) => (
                              <Cell
                                key={`cls-${String(i)}`}
                                fill={CORES_CLASSIFICACAO[i % CORES_CLASSIFICACAO.length]}
                              />
                            ))}
                          </Bar>
                        </BarChart>
                      </ResponsiveContainer>
                    ) : (
                      <p className="dashboard-sem-dados">Nenhuma avaliação neste período.</p>
                    )}
                  </div>
                </div>
              </div>
            </section>
          ) : null}

          <div className="dashboard-section-head">
            <h2 className="dashboard-section-head__title">
              <Presentation size={22} strokeWidth={2} aria-hidden />
              Visualizações
            </h2>
            <p className="dashboard-section-head__sub">Gráficos alinhados ao período aplicado nos filtros</p>
          </div>
          <section className="dashboard-charts-grid" aria-label="Gráficos">
            <div className="card dashboard-chart-card dashboard-card--elevated">
              <h3 className="dashboard-chart-title">
                <PieChartLucide size={20} strokeWidth={2} aria-hidden />
                Cobertura · avaliados no período
              </h3>
              <p className="dashboard-chart-desc">Participação dos fornecedores elegíveis (vínculo + mês ativo).</p>
              <div className="dashboard-chart-slot dashboard-chart-slot--md">
                {pizza.some((x) => x.value > 0) ? (
                  <ResponsiveContainer>
                    <PieChart>
                      <Pie
                        data={pizza}
                        dataKey="value"
                        nameKey="name"
                        cx="50%"
                        cy="50%"
                        innerRadius={48}
                        outerRadius={92}
                        paddingAngle={1}
                      >
                        {pizza.map((_, i) => (
                          <Cell key={`c-${String(i)}`} fill={pieColors[i % pieColors.length]} />
                        ))}
                      </Pie>
                      <Tooltip
                        formatter={(v, name) => [fmtInt(v), caixaAlta(String(name ?? 'Quantidade'))]}
                      />
                      <Legend formatter={(value) => caixaAlta(String(value))} />
                    </PieChart>
                  </ResponsiveContainer>
                ) : (
                  <p className="dashboard-sem-dados">Nenhum dado para este período.</p>
                )}
              </div>
            </div>

            <div className="card dashboard-chart-card dashboard-card--elevated">
              <h3 className="dashboard-chart-title">
                <Gauge size={20} strokeWidth={2} aria-hidden />
                Desempenho vs meta ({totais.meta_satisfacao_percentual}%)
              </h3>
              <p className="dashboard-chart-desc">Por avaliação individual (nota mínima 75%).</p>
              <div className="dashboard-chart-slot dashboard-chart-slot--md">
                {totais.total_avaliacoes > 0 ? (
                  <ResponsiveContainer>
                    <BarChart data={barras} margin={{ left: 8, right: 16 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e8f5e9" />
                      <XAxis
                        dataKey="name"
                        tick={{ fontSize: 11 }}
                        interval={0}
                        tickFormatter={caixaAlta}
                      />
                      <YAxis allowDecimals={false} />
                      <Tooltip formatter={(v) => [fmtInt(v), caixaAlta('Avaliações')]} />
                      <Bar dataKey="value">
                        {barras.map((_, i) => (
                          <Cell key={`b-${String(i)}`} fill={barColors[i % barColors.length]} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                ) : (
                  <p className="dashboard-sem-dados">Nenhuma avaliação neste período.</p>
                )}
              </div>
            </div>

            <div className="card dashboard-chart-card dashboard-chart-card--wide dashboard-card--elevated">
              <h3 className="dashboard-chart-title">
                <TrendingUp size={20} strokeWidth={2} aria-hidden />
                Evolução mensal
              </h3>
              <p className="dashboard-chart-desc">
                Avaliações aprovadas criadas por mês, dentro do período filtrado.
              </p>
              <div className="dashboard-chart-slot dashboard-chart-slot--lg">
                {linha.length > 0 ? (
                  <ResponsiveContainer>
                    <LineChart data={linha} margin={{ left: 8, right: 16 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e8f5e9" />
                      <XAxis dataKey="label" tick={{ fontSize: 11 }} tickFormatter={caixaAlta} />
                      <YAxis allowDecimals={false} />
                      <Tooltip
                        formatter={(v) => [fmtInt(v), caixaAlta('Avaliações')]}
                        labelFormatter={(l) =>
                          l != null && l !== '' ? caixaAlta(`Mês: ${String(l)}`) : ''
                        }
                      />
                      <Line
                        type="monotone"
                        dataKey="total"
                        stroke={COR_VERDE}
                        strokeWidth={2}
                        dot={{ r: 4 }}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                ) : (
                  <p className="dashboard-sem-dados">Sem avaliações por mês neste período.</p>
                )}
              </div>
            </div>
          </section>
        </>
      ) : null}
    </div>
  )
}
