/** Ítens do menu Admin (fonte única para nav + página). */
export const ADMIN_TABS = [
  { id: 'dashboard', label: 'Dashboard' },
  { id: 'responsaveis', label: 'Delegação de responsáveis' },
  { id: 'agendamentos', label: 'Agendamento de notificações' },
  { id: 'templates', label: 'Templates de e-mail' },
  { id: 'envios', label: 'Histórico de envios' },
]

export const ADMIN_TAB_IDS = new Set(ADMIN_TABS.map((t) => t.id))

/** URL da aba: dashboard sem query; demais com ?tab= */
export function adminHrefForTab(tabId) {
  return tabId === 'dashboard' ? '/admin' : `/admin?tab=${encodeURIComponent(tabId)}`
}
