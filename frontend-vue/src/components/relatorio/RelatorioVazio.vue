<!-- Aviso mostrado quando ainda não há planilha processada (usado no relatório, na validação e no dashboard). Quem só consulta (gestor) não vê o botão de envio.
     Se não há planilha aberta nesta sessão mas já existe carga liberada no banco, explica isso, para não parecer que os dados sumiram. -->
<template>
  <section class="max-w-lg mx-auto text-center bg-white border border-blue-secondary/80 rounded-2xl p-10 shadow-sm mt-10">
    <div class="w-12 h-12 mx-auto rounded-full bg-blue-primary/10 text-blue-primary flex items-center justify-center mb-4" aria-hidden="true">
      <svg class="w-6 h-6" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
        <path stroke-linecap="round" stroke-linejoin="round" d="M9 17v-6m3 6V7m3 10v-3M5 21h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v14a2 2 0 002 2z" />
      </svg>
    </div>
    <h1 class="font-display font-bold text-2xl">{{ cargaNoBanco ? 'Nenhuma planilha aberta agora' : titulo }}</h1>
    <!-- O slot troca o conteúdo padrão (ex.: painel esperando liberação). -->
    <slot>
      <!-- Carga já liberada: os clientes estão no banco e no Dashboard; esta tela trabalha só com a planilha aberta. -->
      <template v-if="cargaNoBanco">
        <p class="mt-2 text-sm text-regular">
          A última carga, com <strong class="text-black-dark">{{ store.quantidadeLiberados }} {{ store.quantidadeLiberados === 1 ? 'cliente' : 'clientes' }}</strong>,
          foi liberada<template v-if="store.liberacao.por?.nome"> por <strong class="text-black-dark">{{ store.liberacao.por.nome }}</strong></template>
          em <time :datetime="dataISO(store.liberacao.em)">{{ formatarData(store.liberacao.em) }}</time> e já está no Dashboard.
        </p>
        <p class="mt-2 text-sm text-regular">
          Esta tela mostra a planilha que está sendo conferida agora. Para conferir de novo, envie a planilha.
        </p>
        <div class="mt-6 flex flex-wrap justify-center gap-3">
          <BotaoBase href="#/dashboard" tamanho="lg">Ver dashboard</BotaoBase>
          <BotaoBase v-if="auth.pode('enviar_planilha')" href="#/upload" tamanho="lg" variante="contorno">Enviar planilha</BotaoBase>
        </div>
      </template>
      <template v-else-if="auth.pode('enviar_planilha')">
        <p class="mt-2 text-sm text-regular">{{ texto }}</p>
        <BotaoBase href="#/upload" tamanho="lg" class="mt-6">Enviar planilha</BotaoBase>
      </template>
      <p v-else class="mt-2 text-sm text-regular">Ainda não há planilha conferida. Quando a equipe de operações enviar uma, ela aparece aqui.</p>
    </slot>
  </section>
</template>

<script setup>
import { computed, onMounted } from 'vue'
import BotaoBase from '../ui/BotaoBase.vue'
import { useAutenticacaoStore } from '../../stores/autenticacaoStore'
import { useUploadStore } from '../../stores/uploadStore'
import { formatarData, dataISO } from '../../utils/formatadores'

const auth = useAutenticacaoStore()
const store = useUploadStore()

defineProps({
  titulo: { type: String, default: 'Nenhum relatório disponível' },
  texto: { type: String, default: 'Envie e confira uma planilha na tela Enviar planilha para gerar o relatório.' }
})

// Sem planilha nesta sessão, mas com carga liberada no banco (ex.: depois de recarregar a página).
const cargaNoBanco = computed(() => !store.quantidadeLinhas && store.liberada)

// Busca a última carga no banco (GET /api/uploads). Não faz nada se já houver planilha aberta.
onMounted(() => store.carregarDoBanco())
</script>
