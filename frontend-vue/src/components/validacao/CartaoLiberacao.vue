<!-- Liberação para o painel (o "L" do ETL): só os clientes aprovados e liberados aparecem no Dashboard.
     Estados: aguardando liberação, liberada, ou liberada mas com correções mais novas. -->
<template>
  <section
    aria-labelledby="titulo-liberacao"
    class="rounded-2xl border p-5 md:p-6 flex flex-col md:flex-row md:items-center gap-4"
    :class="ESTILO[estado]"
  >
    <div class="flex-1">
      <h2 id="titulo-liberacao" class="font-display font-bold text-lg">{{ titulo }}</h2>
      <p class="mt-1 text-sm text-regular">
        <template v-if="estado === 'aguardando'">
          {{ textoClientes(store.quantidadeValidas) }} {{ store.quantidadeValidas === 1 ? 'aprovado ainda não aparece' : 'aprovados ainda não aparecem' }} no painel.
          <template v-if="store.quantidadeInvalidas">{{ textoLinhas(store.quantidadeInvalidas) }} com erro {{ store.quantidadeInvalidas === 1 ? 'fica' : 'ficam' }} de fora até {{ store.quantidadeInvalidas === 1 ? 'ser corrigida' : 'serem corrigidas' }}.</template>
        </template>
        <template v-else-if="estado === 'liberada'">
          <span class="block">{{ textoClientes(store.liberacao.quantidade) }} {{ store.liberacao.quantidade === 1 ? 'gravado' : 'gravados' }} no banco e no painel.</span>
          <!-- Quem liberou fica registrado (upload_lote.aprovado_por): é a trilha de auditoria. -->
          <span class="block">
            Liberada por <strong class="text-black-dark">{{ store.liberacao.por?.nome ?? '—' }}</strong> em
            <time :datetime="dataISO(store.liberacao.em)">{{ formatarData(store.liberacao.em) }}</time>.
          </span>
        </template>
        <template v-else>
          Houve correções depois da liberação de <time :datetime="dataISO(store.liberacao.em)">{{ formatarData(store.liberacao.em) }}</time>.
          O painel ainda mostra a versão anterior ({{ textoClientes(store.liberacao.quantidade) }}).
        </template>
      </p>
      <p v-if="podeLiberar && store.edicoesPendentes" class="mt-1 text-sm text-orange-dark">
        Clique em <strong>Conferir de novo</strong> antes de liberar, para as correções valerem.
      </p>
      <!-- Gravação em andamento: com os serviços acordados leva segundos, então mostra só o contador.
           Passou de 30 s, o serviço de análise provavelmente estava dormindo (Render gratuito): explica a espera. -->
      <!-- O contador fica fora do role="status": senão o leitor de tela anunciaria a mensagem a cada segundo. -->
      <p v-if="store.enviando && demorando" class="mt-1 text-sm text-blue-primary font-medium">
        <span role="status">{{ servicoLigando
          ? 'O serviço de análise estava desligado e está ligando. No servidor gratuito pode levar até 3 minutos: não feche esta tela.'
          : 'Gravando os clientes…' }}</span>
        <span class="block mt-0.5 font-normal tabular-nums" aria-hidden="true">Aguardando há {{ tempoDecorrido }}</span>
      </p>
      <p v-if="mensagem" role="status" class="mt-1 text-sm text-orange-dark font-medium">{{ mensagem }}</p>
      <!-- Erro ao salvar (ex.: servidor desligado): a liberação não acontece e dá para tentar de novo. -->
      <p v-if="erro" role="alert" class="mt-1 text-sm text-orange-dark font-medium">{{ erro }}</p>
    </div>

    <div class="flex flex-wrap gap-3 shrink-0">
      <BotaoBase
        v-if="estado !== 'liberada' && podeLiberar"
        :disabled="store.edicoesPendentes > 0 || store.enviando"
        @click="liberar"
      >
        <template v-if="store.enviando">Salvando…</template>
        <template v-else>{{ estado === 'aguardando' ? 'Liberar' : 'Liberar de novo' }} {{ textoClientes(store.quantidadeValidas) }} →</template>
      </BotaoBase>
      <BotaoBase v-if="store.liberada" href="#/dashboard" variante="secundario">Ver painel</BotaoBase>
    </div>
  </section>
</template>

<script setup>
import { ref, computed, onUnmounted } from 'vue'
import BotaoBase from '../ui/BotaoBase.vue'
import { useUploadStore } from '../../stores/uploadStore'
import { useAutenticacaoStore } from '../../stores/autenticacaoStore'
import { formatarData, dataISO } from '../../utils/formatadores'

const store = useUploadStore()
const auth = useAutenticacaoStore()

const ESTILO = {
  aguardando: 'border-blue-primary/40 bg-blue-primary/5',
  liberada: 'border-green/40 bg-green/10',
  desatualizada: 'border-orange/40 bg-orange/10'
}

const mensagem = ref('') // Só aparece se algum cliente foi recusado na conferência final do servidor.
const erro = ref('') // Problema ao salvar (a liberação não aconteceu).
const demorando = ref(false) // Passou de 5 s salvando: mostra o aviso de que o serviço pode estar ligando.
const segundos = ref(0) // Há quanto tempo está salvando (contador do aviso).
let relogio = null
let contador = null
onUnmounted(() => { clearTimeout(relogio); clearInterval(contador) })

// Mais de 30 s gravando: o serviço de análise provavelmente estava dormindo e está ligando.
const servicoLigando = computed(() => segundos.value >= 30)

// Ex.: "45 s" ou "1 min 05 s".
const tempoDecorrido = computed(() => {
  const minutos = Math.floor(segundos.value / 60)
  const resto = segundos.value % 60
  return minutos ? `${minutos} min ${String(resto).padStart(2, '0')} s` : `${resto} s`
})

const podeLiberar = computed(() => auth.pode('aprovar_carga'))

const estado = computed(() => {
  if (!store.liberada) return 'aguardando'
  return store.mudouDesdeLiberacao ? 'desatualizada' : 'liberada'
})

const titulo = computed(() => ({
  aguardando: 'Liberar para o painel',
  liberada: 'Liberada para o painel',
  desatualizada: 'Há correções esperando liberação'
})[estado.value])

function textoClientes(quantidade) {
  return `${quantidade.toLocaleString('pt-BR')} ${quantidade === 1 ? 'cliente' : 'clientes'}`
}

function textoLinhas(quantidade) {
  return `${quantidade.toLocaleString('pt-BR')} ${quantidade === 1 ? 'linha' : 'linhas'}`
}

// Salva no servidor (POST /api/uploads/validadas) e só então mostra os clientes no painel.
async function liberar() {
  mensagem.value = ''
  erro.value = ''
  demorando.value = false
  segundos.value = 0
  relogio = setTimeout(() => { demorando.value = true }, 5000)
  contador = setInterval(() => { segundos.value++ }, 1000)
  const resultado = await store.liberarParaPainel()
  clearTimeout(relogio)
  clearInterval(contador)
  demorando.value = false
  if (!resultado.ok) {
    erro.value = resultado.mensagem
    return
  }
  const recusados = resultado.rejeitadas
  // Deu tudo certo: o próprio cartão já mostra quantos clientes foram gravados e quem liberou (sem repetir).
  mensagem.value = recusados.length
    ? `${textoClientes(recusados.length)} não ${recusados.length === 1 ? 'passou' : 'passaram'} na conferência final e ${recusados.length === 1 ? 'ficou' : 'ficaram'} de fora: ${recusados.map(r => `linha ${r.linha} (${r.motivo})`).join('; ')}.`
    : ''
}
</script>
