import { useEffect, useRef, useState } from 'react'
import {
  AlertCircle,
  Bell,
  CalendarClock,
  CheckCircle2,
  Inbox,
  Loader2,
  Pencil,
  Power,
  RefreshCw,
  Send,
  Trash2,
} from 'lucide-react'
import { api } from '../../api'

const TIPOS = [
  { value: 'LEMBRETE', label: 'Lembrete' },
  { value: 'VENCIMENTO', label: 'Vencimento' },
]

const RECORRENCIAS = [
  { value: 'UNICO', label: 'Uma vez' },
  { value: 'DIARIO', label: 'Diário' },
  { value: 'SEMANAL', label: 'Semanal' },
  { value: 'MENSAL', label: 'Mensal' },
]

const tiposMap = Object.fromEntries(TIPOS.map((t) => [t.value, t.label]))
const recMap = Object.fromEntries(RECORRENCIAS.map((r) => [r.value, r.label]))

function formIso(datetimeLocal) {
  if (!datetimeLocal) return null
  return new Date(datetimeLocal).toISOString()
}

function isoParaInput(iso) {
  if (!iso) return ''
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return ''
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`
}

function formatarEnvio(iso) {
  if (!iso) return '—'
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return '—'
  return d.toLocaleString('pt-BR', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

const ESTADO_FORM_VAZIO = {
  id: null,
  tipo: 'LEMBRETE',
  data_envio: '',
  tipo_recorrencia: 'UNICO',
  template: '',
  ativo: true,
}

export default function AgendamentosTab({ templates }) {
  const [lista, setLista] = useState([])
  const [loading, setLoading] = useState(true)
  const [erro, setErro] = useState('')
  const [sucesso, setSucesso] = useState('')
  const [salvando, setSalvando] = useState(false)
  const [recarregando, setRecarregando] = useState(false)

  const [form, setForm] = useState(ESTADO_FORM_VAZIO)
  const formInicioRef = useRef(null)

  const semTemplates = !templates || templates.length === 0
  const filtroAtivos = templates?.filter((t) => t.ativo) ?? []
  const opcoesTemplate = filtroAtivos.length > 0 ? filtroAtivos : templates

  const carregar = async () => {
    setLoading(true)
    setErro('')
    try {
      const data = await api.getAgendamentos()
      setLista(Array.isArray(data) ? data : [])
    } catch (e) {
      setErro(e?.message || 'Erro ao carregar agendamentos.')
    } finally {
      setLoading(false)
    }
  }

  const atualizarLista = async () => {
    setRecarregando(true)
    setErro('')
    try {
      const data = await api.getAgendamentos()
      setLista(Array.isArray(data) ? data : [])
    } catch (e) {
      setErro(e?.message || 'Erro ao carregar agendamentos.')
    } finally {
      setRecarregando(false)
    }
  }

  useEffect(() => {
    carregar()
  }, [])

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (semTemplates) return
    setErro('')
    setSucesso('')
    setSalvando(true)

    const payload = {
      fornecedor: null,
      tipo: form.tipo,
      data_envio: formIso(form.data_envio),
      tipo_recorrencia: form.tipo_recorrencia,
      template: Number(form.template),
      ativo: !!form.ativo,
    }
    try {
      if (form.id) {
        await api.updateAgendamento(form.id, payload)
        setSucesso('Alterações salvas. O lembrete seguirá a nova programação.')
      } else {
        await api.createAgendamento(payload)
        setSucesso('Agendamento criado. O envio ocorrerá na data definida, se o worker estiver ativo.')
      }
      setForm(ESTADO_FORM_VAZIO)
      await carregar()
    } catch (err) {
      const ne = err?.data?.non_field_errors
      setErro(
        (Array.isArray(ne) && ne[0]) ||
          err?.data?.fornecedor?.[0] ||
          err?.data?.detail ||
          err?.message ||
          'Não foi possível salvar. Verifique os dados e tente de novo.',
      )
    } finally {
      setSalvando(false)
    }
  }

  const editar = (a) => {
    setForm({
      id: a.id,
      tipo: a.tipo,
      data_envio: isoParaInput(a.data_envio),
      tipo_recorrencia: a.tipo_recorrencia,
      template: String(a.template),
      ativo: !!a.ativo,
    })
    setSucesso('')
    setErro('')
    requestAnimationFrame(() => {
      formInicioRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' })
    })
  }

  const cancelarEdicao = () => {
    setForm(ESTADO_FORM_VAZIO)
    setErro('')
    setSucesso('')
  }

  const excluir = async (a) => {
    if (
      !window.confirm(
        `Excluir o agendamento #${a.id}?\n\nEsta ação não pode ser desfeita.`,
      )
    ) {
      return
    }
    try {
      await api.deleteAgendamento(a.id)
      if (form.id === a.id) cancelarEdicao()
      setSucesso('Agendamento removido.')
      await carregar()
    } catch (e) {
      setErro(e?.message || 'Erro ao excluir.')
    }
  }

  const toggle = async (a) => {
    try {
      if (a.ativo) await api.desativarAgendamento(a.id)
      else await api.ativarAgendamento(a.id)
      await carregar()
    } catch (e) {
      setErro(e?.message || 'Erro ao alterar status.')
    }
  }

  const ativosCount = lista.filter((x) => x.ativo).length

  return (
    <div className="agendamentos-page">
      <div ref={formInicioRef} className="card agendamentos-card agendamentos-card--form">
        <header className="agendamentos-card__header">
          <div className="agendamentos-card__title-row">
            <div className="agendamentos-card__icon" aria-hidden>
              <CalendarClock size={18} strokeWidth={2} />
            </div>
            <div>
              <h2 className="agendamentos-card__title">
                {form.id ? (
                  <>
                    Editar agendamento{' '}
                    <span className="agendamentos-id">#{form.id}</span>
                  </>
                ) : (
                  'Novo agendamento'
                )}
              </h2>
              <p className="agendamentos-card__subtitle">
                Programe o envio do mesmo e-mail a todos os gestores e fiscais delegados.
              </p>
            </div>
            {form.id && (
              <span className="agendamentos-pill agendamentos-pill--edicao">Em edição</span>
            )}
          </div>
        </header>

        {semTemplates && (
          <div className="agendamentos-alert agendamentos-alert--warn" role="status">
            <AlertCircle size={20} aria-hidden />
            <div>
              <strong>Não há template disponível.</strong> Cadastre e ative um modelo na aba{' '}
              <strong>Templates de e-mail</strong> antes de agendar.
            </div>
          </div>
        )}

        <form onSubmit={handleSubmit} className="agendamentos-form" noValidate>
          <div className="form-section">
            <h3 className="form-section__titulo">Conteúdo</h3>
            <p className="form-section__descricao">Escolha qual modelo será enviado.</p>
            <div className="form-group agendamentos-form__template">
              <label htmlFor="ag-template">Template de e-mail</label>
              <select
                id="ag-template"
                value={form.template}
                onChange={(e) => setForm((f) => ({ ...f, template: e.target.value }))}
                required
                disabled={semTemplates}
                aria-describedby="ag-template-hint"
              >
                <option value="">{semTemplates ? 'Nenhum template cadastrado' : 'Selecione um modelo'}</option>
                {opcoesTemplate.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.nome}
                    {t.ativo === false ? ' (inativo)' : ''}
                  </option>
                ))}
              </select>
              <p id="ag-template-hint" className="muted" style={{ marginTop: '0.35rem' }}>
                Só templates ativos entram na lista. O texto é o mesmo para cada destinatário.
              </p>
            </div>
          </div>

          <div className="form-section">
            <h3 className="form-section__titulo">Programação</h3>
            <p className="form-section__descricao">
              Tipo de lembrete, repetição e data/hora no seu fuso (horário do navegador).
            </p>
            <div className="grid-2 agendamentos-grid">
              <div className="form-group">
                <label htmlFor="ag-tipo">Tipo</label>
                <select
                  id="ag-tipo"
                  value={form.tipo}
                  onChange={(e) => setForm((f) => ({ ...f, tipo: e.target.value }))}
                >
                  {TIPOS.map((t) => (
                    <option key={t.value} value={t.value}>
                      {t.label}
                    </option>
                  ))}
                </select>
              </div>
              <div className="form-group">
                <label htmlFor="ag-rec">Repetir</label>
                <select
                  id="ag-rec"
                  value={form.tipo_recorrencia}
                  onChange={(e) => setForm((f) => ({ ...f, tipo_recorrencia: e.target.value }))}
                >
                  {RECORRENCIAS.map((r) => (
                    <option key={r.value} value={r.value}>
                      {r.label}
                    </option>
                  ))}
                </select>
              </div>
            </div>
            <div className="grid-2 agendamentos-grid agendamentos-grid--datetime">
              <div className="form-group">
                <label htmlFor="ag-dt">Data e hora do envio</label>
                <input
                  id="ag-dt"
                  type="datetime-local"
                  value={form.data_envio}
                  onChange={(e) => setForm((f) => ({ ...f, data_envio: e.target.value }))}
                  required
                />
              </div>
              <div className="form-group agendamentos-toggle-wrap">
                <span className="agendamentos-toggle-label" id="ag-ativo-label">
                  Situação
                </span>
                <label className="agendamentos-toggle">
                  <input
                    type="checkbox"
                    checked={form.ativo}
                    onChange={(e) => setForm((f) => ({ ...f, ativo: e.target.checked }))}
                    aria-labelledby="ag-ativo-label"
                  />
                  <span className="agendamentos-toggle__text">
                    <Power size={15} aria-hidden />
                    {form.ativo ? 'Ativo (será processado)' : 'Inativo (pausado)'}
                  </span>
                </label>
                <p className="muted" style={{ margin: '0.35rem 0 0' }}>
                  Desative para pausar sem excluir o agendamento.
                </p>
              </div>
            </div>
          </div>

          {erro && (
            <div className="agendamentos-alert agendamentos-alert--error" role="alert">
              <AlertCircle size={20} aria-hidden />
              <div>{erro}</div>
            </div>
          )}
          {sucesso && (
            <div className="agendamentos-alert agendamentos-alert--ok" role="status">
              <CheckCircle2 size={20} aria-hidden />
              <div>{sucesso}</div>
            </div>
          )}

          <div className="agendamentos-form__actions">
            <button
              type="submit"
              className="btn btn-primary agendamentos-btn-primary"
              disabled={salvando || semTemplates}
            >
              {salvando ? (
                <>
                  <Loader2 size={18} className="agendamentos-spin" aria-hidden />
                  Salvando…
                </>
              ) : form.id ? (
                <>
                  <Send size={18} aria-hidden />
                  Salvar alterações
                </>
              ) : (
                <>
                  <Bell size={18} aria-hidden />
                  Criar agendamento
                </>
              )}
            </button>
            {form.id && (
              <button
                type="button"
                className="btn btn-secondary"
                onClick={cancelarEdicao}
                disabled={salvando}
              >
                Cancelar
              </button>
            )}
          </div>
        </form>
      </div>

      <div className="card agendamentos-card agendamentos-card--lista">
        <div className="agendamentos-lista-header">
          <div>
            <h3 className="agendamentos-lista-header__title">
              <span className="agendamentos-lista-header__icon" aria-hidden>
                <Send size={20} />
              </span>
              Seus agendamentos
            </h3>
            <p className="agendamentos-lista-header__meta">
              {loading
                ? 'Carregando…'
                : `${lista.length} registro${lista.length === 1 ? '' : 's'} — ${ativosCount} ativo${ativosCount === 1 ? '' : 's'}`}
            </p>
          </div>
          <button
            type="button"
            className="btn btn-secondary agendamentos-refresh"
            onClick={atualizarLista}
            disabled={loading || recarregando}
            title="Atualizar lista"
          >
            <RefreshCw size={16} className={recarregando ? 'agendamentos-spin' : ''} aria-hidden />
            Atualizar
          </button>
        </div>
        <p className="agendamentos-worker-hint">
          Os e-mails <strong>não</strong> são enviados ao salvar: no servidor deve rodar periodicamente{' '}
          <code>python manage.py processar_notificacoes</code> (ex.: cron a cada minuto). Os
          destinatários são os gestores/fiscais da{' '}
          <strong>delegação de responsáveis</strong>, usando o e-mail do usuário no sistema.
        </p>

        {loading ? (
          <div className="agendamentos-loading" aria-live="polite">
            <Loader2 size={28} className="agendamentos-spin" aria-hidden />
            <p>Carregando agendamentos…</p>
          </div>
        ) : lista.length === 0 ? (
          <div className="agendamentos-empty">
            <Inbox className="agendamentos-empty__icon" size={40} strokeWidth={1.5} aria-hidden />
            <p className="agendamentos-empty__title">Nenhum agendamento ainda</p>
            <p className="agendamentos-empty__text">
              Use o formulário acima para criar o primeiro lembrete. Você verá a lista aqui
              depois de salvar.
            </p>
          </div>
        ) : (
          <div className="tabela-responsiva agendamentos-tabela-wrap">
            <table className="tabela agendamentos-tabela">
              <thead>
                <tr>
                  <th className="agendamentos-tabela__th-id">#</th>
                  <th>Modelo (template)</th>
                  <th>Próximo envio</th>
                  <th>Tipo</th>
                  <th>Repetir</th>
                  <th>Status</th>
                  <th className="agendamentos-tabela__th-acoes">Ações</th>
                </tr>
              </thead>
              <tbody>
                {lista.map((a) => {
                  const editando = form.id === a.id
                  return (
                    <tr
                      key={a.id}
                      className={editando ? 'agendamentos-row--edit' : undefined}
                    >
                      <td className="agendamentos-tabela__id">{a.id}</td>
                      <td>
                        <span className="agendamentos-tmpl">{a.template_detalhe?.nome || '—'}</span>
                      </td>
                      <td>
                        <time dateTime={a.data_envio} className="agendamentos-tabela__quando">
                          {formatarEnvio(a.data_envio)}
                        </time>
                      </td>
                      <td>
                        <span className="agendamentos-tag">{tiposMap[a.tipo] || a.tipo}</span>
                      </td>
                      <td>{recMap[a.tipo_recorrencia] || a.tipo_recorrencia}</td>
                      <td>
                        <span
                          className={`badge ${
                            a.ativo ? 'badge-aprovado agendamentos-badge' : 'badge-reprovado agendamentos-badge'
                          }`}
                        >
                          {a.ativo ? 'Ativo' : 'Inativo'}
                        </span>
                      </td>
                      <td className="agendamentos-tabela__acoes">
                        <div className="agendamentos-acoes">
                          <button
                            type="button"
                            className="btn btn-secondary btn-sm"
                            onClick={() => editar(a)}
                            title="Editar"
                          >
                            <Pencil size={14} aria-hidden />
                            Editar
                          </button>
                          <button
                            type="button"
                            className="btn btn-secondary btn-sm"
                            onClick={() => toggle(a)}
                            title={a.ativo ? 'Desativar' : 'Ativar'}
                          >
                            <Power size={14} aria-hidden />
                            {a.ativo ? 'Pausar' : 'Ativar'}
                          </button>
                          <button
                            type="button"
                            className="btn btn-danger btn-sm"
                            onClick={() => excluir(a)}
                            title="Excluir"
                          >
                            <Trash2 size={14} aria-hidden />
                            Excluir
                          </button>
                        </div>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
