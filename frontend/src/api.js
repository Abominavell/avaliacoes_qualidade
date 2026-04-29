/**
 * Cliente da API de Avaliações de Fornecedores.
 * Com o proxy do Vite, /api é encaminhado para http://127.0.0.1:8000/api
 */

const ENV_BASE = import.meta.env.VITE_API_URL;
const BASE = (ENV_BASE && ENV_BASE.trim() ? ENV_BASE : '/api').replace(/\/+$/, '');

function getToken() {
  return localStorage.getItem('token');
}

function getHeaders(useAuth = true) {
  const headers = {
    'Content-Type': 'application/json',
  };
  const token = getToken();
  if (useAuth && token) {
    headers['Authorization'] = `Token ${token}`;
  }
  return headers;
}

async function request(method, path, body = null, useAuth = true) {
  const options = { method, headers: getHeaders(useAuth) };
  if (body && (method === 'POST' || method === 'PUT' || method === 'PATCH')) {
    options.body = JSON.stringify(body);
  }
  const res = await fetch(`${BASE}${path}`, options);
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = data?.detail;
    const detailStr =
      typeof detail === 'string'
        ? detail
        : Array.isArray(detail) && detail.length
          ? String(detail[0])
          : null;
    const err = new Error(
      detailStr ||
        data?.erro ||
        data?.username?.[0] ||
        res.statusText ||
        'Erro na requisição',
    );
    err.status = res.status;
    err.data = data;
    throw err;
  }
  return data;
}

export const api = {
  async login(username, password) {
    const res = await fetch(`${BASE}/token/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password }),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      const err = new Error(data?.erro || data?.detail || 'Falha no login');
      err.status = res.status;
      err.data = data;
      throw err;
    }

    if (data?.token) {
      localStorage.setItem('token', data.token);
      // Buscar e guardar dados do usuário logado, incluindo nome completo
      try {
        const me = await request('GET', '/me/');
        localStorage.setItem('user', JSON.stringify(me));
        data.user = me;
      } catch {
        // Se falhar o /me/, não quebra o login
      }
    }
    return data;
  },

  logout() {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
  },

  async getMe() {
    return request('GET', '/me/');
  },

  async alterarSenha(payload) {
    return request('POST', '/me/alterar-senha/', payload);
  },

  async getAvaliacoes() {
    return request('GET', '/avaliacoes/');
  },

  /**
   * Dashboard administrativo (ADMIN). Query opcional: { ano, meses: number[] }.
   * Sem parâmetros = período total.
   */
  async getDashboard(params = {}) {
    const qs = new URLSearchParams();
    if (params.ano !== undefined && params.ano !== null && params.ano !== '') {
      qs.set('ano', String(params.ano));
    }
    if (Array.isArray(params.meses) && params.meses.length) {
      qs.set('meses', params.meses.join(','));
    }
    const sufixo = qs.toString() ? `?${qs.toString()}` : '';
    return request('GET', `/avaliacoes/dashboard/${sufixo}`);
  },

  async getAvaliacao(id) {
    return request('GET', `/avaliacoes/${id}/`);
  },

  async createAvaliacao(payload) {
    return request('POST', '/avaliacoes/', payload);
  },

  async aprovarReprovar(id, status) {
    return request('PATCH', `/avaliacoes/${id}/`, { status });
  },

  async getFornecedores(params = {}) {
    const qs = new URLSearchParams(
      Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== ''),
    ).toString();
    const sufixo = qs ? `?${qs}` : '';
    return request('GET', `/fornecedores/${sufixo}`);
  },

  async getFornecedoresAcessiveis() {
    return request('GET', '/notificacoes/fornecedores-acessiveis/');
  },

  async getContratos() {
    return request('GET', '/contratos/');
  },

  // -------- ADMIN: usuários para seleção --------
  async getUsuariosSelecao() {
    return request('GET', '/notificacoes/usuarios-selecao/');
  },

  // -------- ADMIN: responsáveis por fornecedor --------
  async getResponsaveis() {
    return request('GET', '/notificacoes/responsaveis/');
  },

  async definirResponsaveis(payload) {
    return request('POST', '/notificacoes/responsaveis/definir/', payload);
  },

  async patchResponsavelMesCorrente(responsavelId, ativoMesCorrente) {
    return request('PATCH', `/notificacoes/responsaveis/${responsavelId}/`, {
      ativo_avaliacao_mes_corrente: ativoMesCorrente,
    });
  },

  async getHistoricoResponsaveis(fornecedorId) {
    const qs = fornecedorId ? `?fornecedor=${fornecedorId}` : '';
    return request('GET', `/notificacoes/responsaveis/historico/${qs}`);
  },

  // -------- ADMIN: templates --------
  async getTemplates() {
    return request('GET', '/notificacoes/templates/');
  },

  async createTemplate(payload) {
    return request('POST', '/notificacoes/templates/', payload);
  },

  async updateTemplate(id, payload) {
    return request('PUT', `/notificacoes/templates/${id}/`, payload);
  },

  async deleteTemplate(id) {
    return request('DELETE', `/notificacoes/templates/${id}/`);
  },

  // -------- ADMIN: agendamentos --------
  async getAgendamentos(filtros = {}) {
    const params = new URLSearchParams(filtros).toString();
    return request('GET', `/notificacoes/agendamentos/${params ? `?${params}` : ''}`);
  },

  async createAgendamento(payload) {
    return request('POST', '/notificacoes/agendamentos/', payload);
  },

  async updateAgendamento(id, payload) {
    return request('PATCH', `/notificacoes/agendamentos/${id}/`, payload);
  },

  async deleteAgendamento(id) {
    return request('DELETE', `/notificacoes/agendamentos/${id}/`);
  },

  async ativarAgendamento(id) {
    return request('POST', `/notificacoes/agendamentos/${id}/ativar/`);
  },

  async desativarAgendamento(id) {
    return request('POST', `/notificacoes/agendamentos/${id}/desativar/`);
  },

  // -------- ADMIN: auditoria de envios --------
  async getEnvios(filtros = {}) {
    const params = new URLSearchParams(filtros).toString();
    return request('GET', `/notificacoes/envios/${params ? `?${params}` : ''}`);
  },

  async downloadRelatorioAvaliacao(id) {
    const token = getToken();
    const res = await fetch(`${BASE}/avaliacoes/${id}/relatorio/`, {
      method: 'GET',
      headers: token ? { Authorization: `Token ${token}` } : {},
    });
    if (!res.ok) {
      const data = await res.text().catch(() => '');
      const err = new Error(`Erro ao gerar relatório (${res.status}): ${data}`);
      err.status = res.status;
      throw err;
    }
    const blob = await res.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `relatorio_avaliacao_${id}.pdf`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.URL.revokeObjectURL(url);
  },
};

export { getToken };
