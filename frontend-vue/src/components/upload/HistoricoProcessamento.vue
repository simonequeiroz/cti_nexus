<!-- Histórico: as planilhas conferidas nesta visita (quem enviou, quando e o resultado) e, embaixo, as cargas já gravadas no banco.
     As desta visita ficam só na memória do navegador; as do banco vêm de GET /api/uploads e continuam depois de recarregar.
     Os erros linha a linha ficam só na Validação. -->
<template>
  <CartaoPainel titulo="Histórico de envios" descricao="As planilhas conferidas nesta visita (somem ao recarregar a página) e as cargas já liberadas, gravadas no banco.">
    <template #acoes>
      <button
        v-if="store.historico.length && auth.pode('limpar_historico')"
        type="button"
        class="text-xs font-semibold text-regular hover:text-orange transition-colors"
        @click="store.limparHistorico()"
      >
        Limpar histórico
      </button>
    </template>

    <TabelaDados v-if="store.historico.length" legenda="Planilhas enviadas nesta visita" :colunas="COLUNAS">
      <tr v-for="registro in store.historico" :key="registro.id">
        <td class="pl-6 pr-4 py-2.5 font-mono whitespace-nowrap">
          <time class="block" :datetime="dataISO(registro.dataProcessamento)">{{ formatarData(registro.dataProcessamento) }}</time>
          <span v-if="registro.duracaoMs" class="block text-xs text-regular">conferida em {{ formatarDuracao(registro.duracaoMs) }}</span>
        </td>
        <th scope="row" class="px-4 py-2.5 max-w-[220px] font-normal text-left">
          <span class="block truncate" :title="registro.nomeArquivo">{{ registro.nomeArquivo }}</span>
          <!-- Leitura que falhou: o motivo (ex.: coluna faltando) só existe aqui, porque a Validação não abre. -->
          <span v-if="registro.motivo" class="block text-xs text-red-700 whitespace-normal">{{ registro.motivo }}</span>
        </th>
        <td class="px-4 py-2.5 whitespace-nowrap">{{ registro.enviadoPor?.nome ?? '—' }}</td>
        <td class="px-4 py-2.5 text-right font-mono whitespace-nowrap">{{ formatarTamanho(registro.tamanhoArquivo) }}</td>
        <td class="px-4 py-2.5 text-right font-mono">{{ registro.totalLinhas }}</td>
        <td class="px-4 py-2.5 text-right font-mono text-green">{{ registro.validas }}</td>
        <td class="px-4 py-2.5 text-right font-mono" :class="{ 'text-orange': registro.invalidas }">{{ registro.invalidas }}</td>
        <td class="px-4 py-2.5 text-right font-mono">{{ formatarPercentual(registro.percentualValido) }}</td>
        <td class="px-4 py-2.5">
          <EtiquetaBase :cor="corDoStatus(registro.status)">{{ registro.status }}</EtiquetaBase>
          <span v-if="registro.liberadoPor" class="block mt-1 text-xs text-green-dark whitespace-nowrap">liberada por {{ registro.liberadoPor.nome }}</span>
        </td>
        <td class="px-4 pr-6 py-2.5 text-right">
          <!-- Só a planilha aberta pode ser corrigida; as anteriores já foram substituídas. -->
          <a
            v-if="registro.id === store.idHistoricoAtual && registro.invalidas"
            href="#/validacao"
            class="text-xs font-semibold text-blue-primary hover:underline whitespace-nowrap"
          >
            Corrigir →
          </a>
        </td>
      </tr>
    </TabelaDados>
    <MensagemVazia v-else>Nenhuma planilha conferida nesta visita.</MensagemVazia>

    <!-- Cargas gravadas no banco: o que foi liberado para o painel, em qualquer visita. -->
    <template v-if="cargas.length">
      <h3 class="px-6 pt-5 pb-2 text-xs font-mono uppercase tracking-wider text-regular border-t border-blue-secondary/60">Cargas liberadas (gravadas no banco)</h3>
      <TabelaDados legenda="Cargas liberadas e gravadas no banco" :colunas="COLUNAS_CARGAS">
        <tr v-for="(carga, i) in cargas" :key="carga.id">
          <td class="pl-6 pr-4 py-2.5 font-mono whitespace-nowrap">
            <time :datetime="dataISO(carga.criadoEm)">{{ formatarData(carga.criadoEm) }}</time>
          </td>
          <th scope="row" class="px-4 py-2.5 max-w-[220px] font-normal text-left">
            <span class="block truncate" :title="carga.arquivoNome">{{ carga.arquivoNome || '—' }}</span>
          </th>
          <td class="px-4 py-2.5 whitespace-nowrap">{{ carga.enviadoPor?.nome ?? '—' }}</td>
          <td class="px-4 py-2.5 whitespace-nowrap">{{ carga.aprovadoPor?.nome ?? '—' }}</td>
          <td class="px-4 py-2.5 text-right font-mono">{{ carga.totalLinhas }}</td>
          <td class="px-4 py-2.5 text-right font-mono text-green">{{ carga.linhasValidas }}</td>
          <td class="px-4 py-2.5 text-right font-mono" :class="{ 'text-orange': carga.linhasInvalidas }">{{ carga.linhasInvalidas }}</td>
          <td class="px-4 pr-6 py-2.5">
            <EtiquetaBase v-if="i === 0" cor="bg-green/15 text-green-dark">No Dashboard</EtiquetaBase>
            <span v-else class="text-xs text-regular">anterior</span>
          </td>
        </tr>
      </TabelaDados>
      <p class="px-6 py-3 text-xs text-regular">
        O Dashboard mostra sempre a carga mais recente; as anteriores ficam guardadas só como histórico.
        <template v-if="totalDeCargas > cargas.length">Mostrando as {{ cargas.length }} mais recentes de {{ totalDeCargas }}.</template>
      </p>
    </template>
  </CartaoPainel>
</template>

<script setup>
import CartaoPainel from '../ui/CartaoPainel.vue'
import TabelaDados from '../ui/TabelaDados.vue'
import EtiquetaBase from '../ui/EtiquetaBase.vue'
import MensagemVazia from '../ui/MensagemVazia.vue'
import { useUploadStore } from '../../stores/uploadStore'
import { useAutenticacaoStore } from '../../stores/autenticacaoStore'
import { corDoStatus } from '../../constants/validacao'
import { formatarData, formatarTamanho, formatarDuracao, formatarPercentual, dataISO } from '../../utils/formatadores'
import { ref, computed, onMounted } from 'vue'
import { listarCargas } from '../../services/dashboardService'

const COLUNAS = [
  { rotulo: 'Data' },
  { rotulo: 'Arquivo' },
  { rotulo: 'Enviado por' },
  { rotulo: 'Tamanho', classe: 'text-right' },
  { rotulo: 'Linhas', classe: 'text-right' },
  { rotulo: 'Aprovadas', classe: 'text-right' },
  { rotulo: 'Com erro', classe: 'text-right' },
  { rotulo: '% aprovado', classe: 'text-right' },
  { rotulo: 'Situação' },
  { rotulo: 'Ações', oculto: true }
]

const COLUNAS_CARGAS = [
  { rotulo: 'Data' },
  { rotulo: 'Arquivo' },
  { rotulo: 'Enviado por' },
  { rotulo: 'Liberado por' },
  { rotulo: 'Linhas', classe: 'text-right' },
  { rotulo: 'Aprovadas', classe: 'text-right' },
  { rotulo: 'Com erro', classe: 'text-right' },
  { rotulo: 'Situação' }
]
const MAXIMO_DE_CARGAS = 5 // As mais recentes: o histórico não precisa listar todas.

const store = useUploadStore()
const auth = useAutenticacaoStore()

// Cargas gravadas no banco (a mais nova primeiro). A primeira é a que o painel mostra.
const todasAsCargas = ref([])
const cargas = computed(() => todasAsCargas.value.slice(0, MAXIMO_DE_CARGAS))
const totalDeCargas = computed(() => todasAsCargas.value.length)

onMounted(async () => {
  try {
    // A data chega do banco como texto ISO; os formatadores esperam um Date.
    todasAsCargas.value = (await listarCargas()).map(carga => ({ ...carga, criadoEm: carga.criadoEm ? new Date(carga.criadoEm) : null }))
  } catch {
    // Sem resposta do servidor: o histórico mostra só as planilhas desta visita.
  }
})
</script>
