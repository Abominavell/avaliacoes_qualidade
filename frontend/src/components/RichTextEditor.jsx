import { useEffect, useImperativeHandle, useRef, forwardRef, useState } from 'react'
import {
  Bold,
  Italic,
  Underline,
  List,
  ListOrdered,
  AlignLeft,
  AlignCenter,
  AlignRight,
  Link as LinkIcon,
  Palette,
  Eraser,
  Heading,
  Undo2,
  Redo2,
} from 'lucide-react'

/**
 * Editor WYSIWYG simples baseado em contentEditable + document.execCommand.
 * Pensado para usuários leigos: os botões da barra dispensam o conhecimento
 * de HTML. O valor trafega como HTML (compatível com o backend atual).
 *
 * Props:
 *   value (string, HTML) — conteúdo controlado pelo pai.
 *   onChange (fn(html)) — invocado ao modificar o conteúdo.
 *   placeholder (string) — texto exibido quando vazio.
 *   ref — expõe { insertHtml(html), focus() }.
 */
const RichTextEditor = forwardRef(function RichTextEditor(
  { value, onChange, placeholder = 'Escreva aqui...' },
  ref,
) {
  const areaRef = useRef(null)
  const [mostrarCores, setMostrarCores] = useState(false)

  useImperativeHandle(ref, () => ({
    insertHtml(html) {
      focarEditor()
      document.execCommand('insertHTML', false, html)
      dispararOnChange()
    },
    focus() {
      focarEditor()
    },
  }))

  useEffect(() => {
    if (!areaRef.current) return
    if (value === areaRef.current.innerHTML) return
    areaRef.current.innerHTML = value || ''
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [value])

  const focarEditor = () => {
    if (areaRef.current) areaRef.current.focus()
  }

  const dispararOnChange = () => {
    if (!areaRef.current) return
    onChange && onChange(areaRef.current.innerHTML)
  }

  const comando = (cmd, valor = null) => {
    focarEditor()
    document.execCommand(cmd, false, valor)
    dispararOnChange()
  }

  const inserirLink = () => {
    focarEditor()
    const url = window.prompt('Endereço do link (URL):', 'https://')
    if (!url) return
    document.execCommand('createLink', false, url)
    dispararOnChange()
  }

  const aplicarTitulo = () => comando('formatBlock', '<h3>')
  const removerTitulo = () => comando('formatBlock', '<p>')

  const cores = [
    { cor: '#111111', nome: 'Preto' },
    { cor: '#2e7d32', nome: 'Verde' },
    { cor: '#1565c0', nome: 'Azul' },
    { cor: '#c62828', nome: 'Vermelho' },
    { cor: '#ef6c00', nome: 'Laranja' },
    { cor: '#6a1b9a', nome: 'Roxo' },
  ]

  const tamanhoIcone = 16

  return (
    <div className="rte">
      <div className="rte__toolbar">
        <button
          type="button"
          className="rte__btn"
          title="Negrito (Ctrl+B)"
          onMouseDown={(e) => e.preventDefault()}
          onClick={() => comando('bold')}
        >
          <Bold size={tamanhoIcone} />
        </button>
        <button
          type="button"
          className="rte__btn"
          title="Itálico (Ctrl+I)"
          onMouseDown={(e) => e.preventDefault()}
          onClick={() => comando('italic')}
        >
          <Italic size={tamanhoIcone} />
        </button>
        <button
          type="button"
          className="rte__btn"
          title="Sublinhado (Ctrl+U)"
          onMouseDown={(e) => e.preventDefault()}
          onClick={() => comando('underline')}
        >
          <Underline size={tamanhoIcone} />
        </button>

        <span className="rte__sep" />

        <button
          type="button"
          className="rte__btn"
          title="Transformar em título"
          onMouseDown={(e) => e.preventDefault()}
          onClick={aplicarTitulo}
        >
          <Heading size={tamanhoIcone} />
        </button>
        <button
          type="button"
          className="rte__btn"
          title="Parágrafo normal"
          onMouseDown={(e) => e.preventDefault()}
          onClick={removerTitulo}
        >
          <span style={{ fontWeight: 500, fontSize: 12 }}>P</span>
        </button>

        <span className="rte__sep" />

        <button
          type="button"
          className="rte__btn"
          title="Lista com marcadores"
          onMouseDown={(e) => e.preventDefault()}
          onClick={() => comando('insertUnorderedList')}
        >
          <List size={tamanhoIcone} />
        </button>
        <button
          type="button"
          className="rte__btn"
          title="Lista numerada"
          onMouseDown={(e) => e.preventDefault()}
          onClick={() => comando('insertOrderedList')}
        >
          <ListOrdered size={tamanhoIcone} />
        </button>

        <span className="rte__sep" />

        <button
          type="button"
          className="rte__btn"
          title="Alinhar à esquerda"
          onMouseDown={(e) => e.preventDefault()}
          onClick={() => comando('justifyLeft')}
        >
          <AlignLeft size={tamanhoIcone} />
        </button>
        <button
          type="button"
          className="rte__btn"
          title="Centralizar"
          onMouseDown={(e) => e.preventDefault()}
          onClick={() => comando('justifyCenter')}
        >
          <AlignCenter size={tamanhoIcone} />
        </button>
        <button
          type="button"
          className="rte__btn"
          title="Alinhar à direita"
          onMouseDown={(e) => e.preventDefault()}
          onClick={() => comando('justifyRight')}
        >
          <AlignRight size={tamanhoIcone} />
        </button>

        <span className="rte__sep" />

        <button
          type="button"
          className="rte__btn"
          title="Inserir link"
          onMouseDown={(e) => e.preventDefault()}
          onClick={inserirLink}
        >
          <LinkIcon size={tamanhoIcone} />
        </button>

        <div className="rte__cores-wrap" onMouseLeave={() => setMostrarCores(false)}>
          <button
            type="button"
            className="rte__btn"
            title="Cor do texto"
            onMouseDown={(e) => e.preventDefault()}
            onClick={() => setMostrarCores((v) => !v)}
          >
            <Palette size={tamanhoIcone} />
          </button>
          {mostrarCores && (
            <div className="rte__cores">
              {cores.map((c) => (
                <button
                  key={c.cor}
                  type="button"
                  className="rte__cor"
                  title={c.nome}
                  style={{ background: c.cor }}
                  onMouseDown={(e) => e.preventDefault()}
                  onClick={() => {
                    comando('foreColor', c.cor)
                    setMostrarCores(false)
                  }}
                />
              ))}
            </div>
          )}
        </div>

        <span className="rte__sep" />

        <button
          type="button"
          className="rte__btn"
          title="Desfazer (Ctrl+Z)"
          onMouseDown={(e) => e.preventDefault()}
          onClick={() => comando('undo')}
        >
          <Undo2 size={tamanhoIcone} />
        </button>
        <button
          type="button"
          className="rte__btn"
          title="Refazer (Ctrl+Y)"
          onMouseDown={(e) => e.preventDefault()}
          onClick={() => comando('redo')}
        >
          <Redo2 size={tamanhoIcone} />
        </button>
        <button
          type="button"
          className="rte__btn"
          title="Limpar formatação"
          onMouseDown={(e) => e.preventDefault()}
          onClick={() => comando('removeFormat')}
        >
          <Eraser size={tamanhoIcone} />
        </button>
      </div>

      <div
        ref={areaRef}
        className="rte__area"
        contentEditable
        suppressContentEditableWarning
        onInput={dispararOnChange}
        onBlur={dispararOnChange}
        data-placeholder={placeholder}
      />
    </div>
  )
})

export default RichTextEditor
