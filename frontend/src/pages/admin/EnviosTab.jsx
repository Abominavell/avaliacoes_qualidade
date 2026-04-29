import { useEffect, useState } from 'react'
import { api } from '../../api'

export default function EnviosTab({ fornecedores }) {
  const [lista, setLista] = useState([])
  const [loading, setLoading] = useState(true)
  const [filtro, setFiltro] = useState('')

  const carregar = async () => {
    setLoading(true)
    try {
      const params = filtro ? { fornecedor: filtro } : {}
      const data = await api.getEnvios(params)
      setLista(Array.isArray(data) ? data : [])
    } catch (_err) {
      setLista([])
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    carregar()
  }, [filtro])

  return (
    <div className="card">
      <h2 style={{ marginTop: 0 }}>Histórico de envios</h2>
      <div className="form-group" style={{ maxWidth: 420 }}>
        <label>Filtrar por fornecedor</label>
        <select value={filtro} onChange={(e) => setFiltro(e.target.value)}>
          <option value="">Todos</option>
          {fornecedores.map((f) => (
            <option key={f.id} value={f.id}>
              {f.nome_fantasia}
            </option>
          ))}
        </select>
      </div>

      {loading ? (
        <div>Carregando...</div>
      ) : lista.length === 0 ? (
        <div style={{ color: '#666' }}>Nenhum envio registrado.</div>
      ) : (
        <div className="tabela-responsiva">
          <table className="tabela">
            <thead>
              <tr>
                <th>Data/Hora</th>
                <th>Destinatário</th>
                <th>Fornecedor</th>
                <th>Tipo</th>
              </tr>
            </thead>
            <tbody>
              {lista.map((n) => (
                <tr key={n.id}>
                  <td>{new Date(n.data_envio).toLocaleString('pt-BR')}</td>
                  <td>{n.usuario_nome}</td>
                  <td>{n.fornecedor_nome}</td>
                  <td>{n.tipo}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
