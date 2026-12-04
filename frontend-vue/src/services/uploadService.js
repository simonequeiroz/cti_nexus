// Chamadas do envio da planilha à API do Spring (UploadController.java e ClienteController.java).
// A leitura do painel (GET /clientes e GET /uploads) fica no dashboardService.js.
// Quem usa: stores/uploadStore.js.
// Caminho do envio: Front -> UploadController -> UploadService -> ClienteValidacaoService -> PythonEtlService -> Python grava no banco.
import api from './api'

// POST /api/uploads/validadas  →  manda os clientes aprovados; o back-end confere de novo e o Python grava.
// Resposta: { loteId, status, arquivoNome, totalLinhas, linhasValidas, linhasInvalidas, linhasComAjuste, rejeitadas }
// Espera até 3 minutos (os outros pedidos esperam 30 s): no Render gratuito o Python pode estar "dormindo"
// e leva quase 1 minuto para ligar antes de gravar.
export const TEMPO_LIBERAR = 180000

export async function enviarClientesValidados(pedido) {
  const { data } = await api.post('/uploads/validadas', pedido, { timeout: TEMPO_LIBERAR })
  return data
}

// GET /api/health/analise  →  pede ao Java para acordar o Python em segundo plano (SaudeController.java).
// Chamado no login e ao abrir uma planilha. Não espera nem mostra erro: é só para adiantar.
export function acordarAnalise() {
  api.get('/health/analise').catch(() => {})
}

// GET /api/clientes/codigos  →  todos os clientes já cadastrados: [{ codigo, nome }]
export async function listarCodigosCadastrados() {
  const { data } = await api.get('/clientes/codigos')
  return data
}
