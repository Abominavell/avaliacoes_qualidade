import { useMemo, useState } from 'react'
import { Trash2, Pencil, Plus, Eye, Send, Sparkles } from 'lucide-react'
import { api } from '../../api'
import RichTextEditor from '../../components/RichTextEditor'

/** Contexto vazio — no envio real, a mesma mensagem HTML/assunto vai a todos. */
const CTX_MENSAGEM_GLOBAL = {
  nome: '',
  fornecedor: '',
  fornecedores: '',
  fornecedores_lista: '',
}

const MODELOS_PRONTOS = [
  {
    id: 'lembrete',
    titulo: 'Lembrete amigável',
    descricao: 'Mensagem única para todos: convite a concluir avaliações no sistema.',
    nome: 'Lembrete de avaliação (envio global)',
    assunto: 'Lembrete: avaliações de fornecedores pendentes no sistema',
    corpo: `
      <p>Prezados responsáveis pelas avaliações de fornecedores,</p>
      <p>Esperamos que se encontrem bem. Este é um <strong>lembrete amigável</strong> para que acessem o <strong>Sistema de Avaliação de Fornecedores</strong> e concluam as avaliações ainda pendentes sob a sua atribuição.</p>
      <p>Reservar alguns minutos para essa tarefa ajuda a manter nossos registros e contratos em dia.</p>
      <p>Em caso de dúvida, procure a equipe de apoio interno.</p>
      <p style="margin-top:1.2em;color:#2e7d32;">Atenciosamente,<br/><strong>Equipe IADVH</strong></p>
    `.trim(),
  },
  {
    id: 'vencimento',
    titulo: 'Prazo / vencimento',
    descricao: 'Tom formal: lembrar prazos sem citar pessoa ou fornecedor específico.',
    nome: 'Alerta de prazo (envio global)',
    assunto: 'Atenção: prazos de avaliação de fornecedores',
    corpo: `
      <p>Prezados,</p>
      <p>Informamos que há <strong>avaliações de fornecedores com prazos a cumprir</strong>. Pedimos a gentileza de acessar o <strong>Sistema de Avaliação de Fornecedores</strong> o quanto antes e finalizar o que ainda estiver em aberto.</p>
      <ul>
        <li>Utilize o seu usuário institucional para entrar no sistema.</li>
        <li>Verifique os fornecedores sob a sua responsabilidade e registre a avaliação.</li>
        <li>Em caso de impedimento, comunique a coordenação.</li>
      </ul>
      <p>A observância dos prazos evita atrasos em relatórios e na gestão contratual.</p>
      <p style="margin-top:1.2em;">Cordiais saudações,<br/><strong>Instituto IADVH</strong></p>
    `.trim(),
  },
  {
    id: 'critico',
    titulo: 'Urgente',
    descricao: 'Destaque em vermelho: prioridade e regularização imediata.',
    nome: 'Ação urgente (envio global)',
    assunto: 'URGENTE: regularizar avaliações pendentes no sistema',
    corpo: `
      <p><span style="color:#c62828;"><strong>ATENÇÃO — AÇÃO NECESSÁRIA</strong></span></p>
      <p>Prezados responsáveis,</p>
      <p>Constatamos <strong>avaliações de fornecedores ainda pendentes</strong> e pedimos a <strong>regularização com urgência</strong>. A não conclusão pode comprometer o acompanhamento contratual e prazos internos.</p>
      <p><strong>O que fazer agora:</strong> acesse o Sistema de Avaliação de Fornecedores e conclua todas as pendências da sua alçada ainda hoje, se possível.</p>
      <p>Se houver impeditivo técnico, responda a este e-mail informando, com cópia para a sua liderança.</p>
      <p style="margin-top:1.2em;color:#37474f;"><strong>Equipe IADVH</strong> — Sistema de Avaliação de Fornecedores</p>
    `.trim(),
  },
]

const ESTADO_INICIAL = {
  id: null,
  nome: '',
  assunto: '',
  corpo_html: '',
  ativo: true,
}

function renderizarComoEnvioGlobal(texto) {
  if (!texto) return ''
  return texto.replace(/{{\s*(\w+)\s*}}/g, (m, chave) => {
    const k = String(chave).toLowerCase()
    if (k in CTX_MENSAGEM_GLOBAL) {
      return CTX_MENSAGEM_GLOBAL[k] ?? ''
    }
    return m
  })
}

export default function TemplatesTab({ templates, onRefresh }) {
  const [form, setForm] = useState(ESTADO_INICIAL)
  const [erro, setErro] = useState('')
  const [sucesso, setSucesso] = useState('')
  const [salvando, setSalvando] = useState(false)
  const [mostrarGaleria, setMostrarGaleria] = useState(false)

  const previewAssunto = useMemo(
    () => renderizarComoEnvioGlobal(form.assunto),
    [form.assunto],
  )
  const previewCorpo = useMemo(
    () => renderizarComoEnvioGlobal(form.corpo_html),
    [form.corpo_html],
  )

  const setCampo = (campo, valor) =>
    setForm((f) => ({ ...f, [campo]: valor }))

  const novoTemplate = () => {
    setForm(ESTADO_INICIAL)
    setErro('')
    setSucesso('')
    setMostrarGaleria(true)
  }

  const aplicarModelo = (m) => {
    setForm({
      id: null,
      nome: m.nome,
      assunto: m.assunto,
      corpo_html: m.corpo,
      ativo: true,
    })
    setMostrarGaleria(false)
    setSucesso(
      'Modelo carregado. Revise o texto e salve — o conteúdo será o mesmo para todos os destinatários.',
    )
  }

  const editarExistente = (t) => {
    setForm({
      id: t.id,
      nome: t.nome,
      assunto: t.assunto,
      corpo_html: t.corpo_html,
      ativo: !!t.ativo,
    })
    setErro('')
    setSucesso('')
    setMostrarGaleria(false)
  }

  const cancelarEdicao = () => {
    setForm(ESTADO_INICIAL)
    setErro('')
    setSucesso('')
  }

  const excluir = async (t) => {
    if (!window.confirm(`Excluir o modelo "${t.nome}"?`)) return
    try {
      await api.deleteTemplate(t.id)
      if (onRefresh) await onRefresh()
      if (form.id === t.id) cancelarEdicao()
    } catch (e) {
      setErro(e?.message || 'Erro ao excluir.')
    }
  }

  const salvar = async (e) => {
    e.preventDefault()
    setErro('')
    setSucesso('')

    if (!form.nome.trim()) {
      setErro('Dê um nome de identificação ao modelo.')
      return
    }
    if (!form.assunto.trim()) {
      setErro('Informe o assunto do e-mail.')
      return
    }
    if (!form.corpo_html.trim()) {
      setErro('Escreva o conteúdo do e-mail.')
      return
    }

    setSalvando(true)
    try {
      const payload = {
        nome: form.nome.trim(),
        assunto: form.assunto.trim(),
        corpo_html: form.corpo_html,
        ativo: !!form.ativo,
      }
      if (form.id) {
        await api.updateTemplate(form.id, payload)
        setSucesso('Modelo atualizado com sucesso.')
      } else {
        await api.createTemplate(payload)
        setSucesso('Modelo criado com sucesso.')
      }
      setForm(ESTADO_INICIAL)
      if (onRefresh) await onRefresh()
    } catch (e) {
      setErro(e?.data?.nome?.[0] || e?.message || 'Erro ao salvar modelo.')
    } finally {
      setSalvando(false)
    }
  }

  return (
    <div>
      {!form.id && mostrarGaleria && (
        <div className="card">
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', marginBottom: '0.5rem' }}>
            <Sparkles size={20} color="#2e7d32" />
            <h2 style={{ margin: 0 }}>Começar a partir de um modelo</h2>
          </div>
          <p style={{ color: '#555', marginTop: 0 }}>
            Cada lembrete usa <strong>um único texto</strong> (assunto e corpo iguais) para
            <strong> todos</strong> os gestores e fiscais. Escolha um modelo, ajuste e salve.
          </p>
          <div className="galeria-modelos">
            {MODELOS_PRONTOS.map((m) => (
              <button
                key={m.id}
                type="button"
                className="cartao-modelo"
                onClick={() => aplicarModelo(m)}
              >
                <div className="cartao-modelo__titulo">{m.titulo}</div>
                <div className="cartao-modelo__descricao">{m.descricao}</div>
                <div className="cartao-modelo__uso">Usar este modelo</div>
              </button>
            ))}
            <button
              type="button"
              className="cartao-modelo cartao-modelo--branco"
              onClick={() => setMostrarGaleria(false)}
            >
              <div className="cartao-modelo__titulo">Começar do zero</div>
              <div className="cartao-modelo__descricao">
                Montar a mensagem global em branco, sem ponto de partida.
              </div>
              <div className="cartao-modelo__uso">Começar em branco</div>
            </button>
          </div>
        </div>
      )}

      <div className="card">
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.5rem' }}>
          <h2 style={{ margin: 0 }}>
            {form.id ? 'Editando modelo' : 'Criar novo modelo de e-mail global'}
          </h2>
          {!form.id && !mostrarGaleria && (
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => setMostrarGaleria(true)}
              style={{ display: 'inline-flex', alignItems: 'center', gap: '0.4rem' }}
            >
              <Sparkles size={16} /> Ver modelos prontos
            </button>
          )}
        </div>

        <p className="muted" style={{ marginTop: '0.5rem', marginBottom: '1rem', fontSize: '0.9rem' }}>
          O que você salvar aqui é enviado <strong>sem alteração</strong> a cada destinatário. Use
          tratamento genérico (ex. “Prezados responsáveis”) e evite conteúdo que dependa de um nome
          ou fornecedor específico.
        </p>

        <form onSubmit={salvar}>
          <div className="form-group">
            <label>Nome do modelo</label>
            <input
              type="text"
              value={form.nome}
              onChange={(e) => setCampo('nome', e.target.value)}
              placeholder="Ex.: Lembrete de avaliação mensal"
              required
            />
            <div className="muted">Identifica o modelo na lista e nos agendamentos.</div>
          </div>

          <div className="form-group">
            <label>Assunto do e-mail</label>
            <input
              type="text"
              value={form.assunto}
              onChange={(e) => setCampo('assunto', e.target.value)}
              placeholder="Ex.: Lembrete: avaliações pendentes no sistema"
              required
            />
          </div>

          <div className="form-group">
            <label>Conteúdo do e-mail</label>
            <RichTextEditor
              value={form.corpo_html}
              onChange={(html) => setCampo('corpo_html', html)}
              placeholder="Escreva a mensagem que todos os destinatários vão receber..."
            />
            <div className="muted">
              Use a barra de ferramentas para negrito, listas, links, etc. Todos recebem o mesmo
              conteúdo.
            </div>
          </div>

          <label style={{ display: 'inline-flex', alignItems: 'center', gap: '0.5rem' }}>
            <input
              type="checkbox"
              checked={!!form.ativo}
              onChange={(e) => setCampo('ativo', e.target.checked)}
            />
            Modelo ativo (pode ser usado em agendamentos)
          </label>

          {erro && <div className="error" style={{ marginTop: '0.75rem' }}>{erro}</div>}
          {sucesso && <div className="success" style={{ marginTop: '0.75rem' }}>{sucesso}</div>}

          <div style={{ display: 'flex', gap: '0.5rem', marginTop: '0.75rem', flexWrap: 'wrap' }}>
            <button type="submit" className="btn btn-primary" disabled={salvando}>
              {salvando ? 'Salvando...' : form.id ? 'Salvar alterações' : 'Criar modelo'}
            </button>
            {(form.id || form.nome) && (
              <button type="button" className="btn btn-secondary" onClick={cancelarEdicao}>
                Cancelar
              </button>
            )}
            {!form.id && (
              <button
                type="button"
                className="btn btn-secondary"
                onClick={novoTemplate}
              >
                <Plus size={16} /> Novo em branco
              </button>
            )}
          </div>
        </form>

        <div className="email-preview" aria-live="polite">
          <div className="email-preview__titulo">
            <Eye size={16} /> Pré-visualização (como no envio — mensagem idêntica para todos)
          </div>
          <div className="email-preview__linha">
            <span className="email-preview__rotulo">De:</span>
            <span>Sistema de Avaliação &lt;noreply@iadvh.org.br&gt;</span>
          </div>
          <div className="email-preview__linha">
            <span className="email-preview__rotulo">Para:</span>
            <span>gestor ou fiscal &lt;destinatario@instituicao.org.br&gt;</span>
          </div>
          <div className="email-preview__linha">
            <span className="email-preview__rotulo">Assunto:</span>
            <span>
              <strong>{previewAssunto || <em style={{ color: '#999' }}>(preencha o assunto)</em>}</strong>
            </span>
          </div>
          <div className="email-preview__corpo">
            {previewCorpo ? (
              // eslint-disable-next-line react/no-danger
              <div dangerouslySetInnerHTML={{ __html: previewCorpo }} />
            ) : (
              <em style={{ color: '#999' }}>
                O conteúdo aparecerá aqui conforme você escreve.
              </em>
            )}
          </div>
          <div className="email-preview__rodape">
            <Send size={14} /> O mesmo assunto e o mesmo corpo serão replicados em cada e-mail
            enfileirado.
          </div>
        </div>
      </div>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>Meus modelos</h3>
        {templates.length === 0 ? (
          <div style={{ color: '#666' }}>
            Ainda não há modelos cadastrados. Comece criando o primeiro acima.
          </div>
        ) : (
          <div className="tabela-responsiva">
            <table className="tabela">
              <thead>
                <tr>
                  <th>Nome</th>
                  <th>Assunto</th>
                  <th>Status</th>
                  <th>Atualizado em</th>
                  <th>Ações</th>
                </tr>
              </thead>
              <tbody>
                {templates.map((t) => (
                  <tr key={t.id} className={form.id === t.id ? 'linha-ativa' : ''}>
                    <td>{t.nome}</td>
                    <td>{t.assunto}</td>
                    <td>
                      <span className={`badge badge-${t.ativo ? 'aprovado' : 'reprovado'}`}>
                        {t.ativo ? 'Ativo' : 'Inativo'}
                      </span>
                    </td>
                    <td>{new Date(t.atualizado_em).toLocaleString('pt-BR')}</td>
                    <td style={{ display: 'flex', gap: '0.3rem', flexWrap: 'wrap' }}>
                      <button
                        className="btn btn-secondary"
                        onClick={() => editarExistente(t)}
                        style={{ display: 'inline-flex', alignItems: 'center', gap: '0.25rem' }}
                      >
                        <Pencil size={14} /> Editar
                      </button>
                      <button
                        className="btn btn-danger"
                        onClick={() => excluir(t)}
                        style={{ display: 'inline-flex', alignItems: 'center', gap: '0.25rem' }}
                      >
                        <Trash2 size={14} /> Excluir
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
