<!-- Boxplot horizontal do faturamento: uma caixa por grupo (segmento ou nível), ordenadas pela mediana.
     Desenhado com HTML e CSS (posições em %), sem biblioteca: o Chart.js não tem boxplot.
     Todos os números (quartis, bigodes, limites, atípicos) vêm prontos do Python (analise.py, função _resumo).

     Leitura: caixa = 50% do meio (Q1 a Q3) · traço escuro = mediana (valor típico) · losango = média
     · bigodes = menor e maior valor que não são atípicos · pontos laranja = clientes fora da curva (clicáveis)
     · linha tracejada = mediana geral, para ver quem está acima ou abaixo do padrão da carteira. -->
<template>
  <figure class="relative">
    <figcaption class="sr-only">{{ descricao }}</figcaption>

    <div class="flex flex-wrap items-center justify-between gap-3 mb-3">
      <p class="text-xs text-regular">Passe o mouse (ou use Tab) sobre um grupo para ver o resumo. Clique num ponto laranja para ver o cliente.</p>
      <label v-if="totalAtipicos" class="inline-flex items-center gap-2 text-xs font-medium text-regular cursor-pointer">
        <input v-model="ocultarAtipicos" type="checkbox" class="accent-blue-primary" />
        Ocultar atípicos (aproximar a escala)
      </label>
    </div>

    <div class="relative" @mouseleave="ativo = null">
      <!-- Linhas de grade e mediana geral, atrás das caixas. -->
      <div class="absolute inset-y-0 left-32 right-2 pointer-events-none" aria-hidden="true">
        <span v-for="marca in marcas" :key="marca" class="absolute inset-y-0 w-px bg-blue-secondary/50" :style="{ left: pos(marca) }"></span>
        <span class="absolute inset-y-0 border-l-2 border-dashed border-black-light" :style="{ left: pos(medianaGeral) }"></span>
      </div>

      <div
        v-for="(grupo, indice) in ordenados"
        :key="grupo.nome"
        class="relative flex items-center h-12 rounded-md outline-none focus-visible:ring-2 focus-visible:ring-blue-primary"
        :class="{ 'bg-surface': ativo === grupo }"
        tabindex="0"
        :aria-label="resumoEmTexto(grupo)"
        @mouseenter="ativo = grupo"
        @focus="ativo = grupo"
        @blur="ativo = null"
      >
        <span class="w-32 shrink-0 pr-3 text-right text-xs text-black-dark truncate" :title="grupo.nome">
          {{ grupo.nome }} <span class="text-regular">(n={{ grupo.quantidade }})</span>
        </span>

        <div class="relative flex-1 h-full mr-2" aria-hidden="true">
          <template v-if="grupo.quantidade >= MINIMO_PARA_CAIXA">
            <!-- Bigodes: linha fina cinza, com tracinhos (caps) nas pontas. -->
            <span class="absolute top-1/2 h-px bg-black-light" :style="{ left: pos(grupo.bigodeInferior), width: larg(grupo.bigodeInferior, limitado(grupo.bigodeSuperior)) }"></span>
            <span class="absolute top-[35%] h-[30%] w-px bg-black-light" :style="{ left: pos(grupo.bigodeInferior) }"></span>
            <span v-if="grupo.bigodeSuperior <= escala.fim" class="absolute top-[35%] h-[30%] w-px bg-black-light" :style="{ left: pos(grupo.bigodeSuperior) }"></span>
            <!-- Caixa: Q1 a Q3, azul claro (mesma cor em todos os grupos). -->
            <span class="absolute top-[20%] h-[60%] rounded bg-blue-primary/20 border border-blue-primary/40" :style="{ left: pos(grupo.q1), width: larg(grupo.q1, limitado(grupo.q3)), minWidth: '3px' }"></span>
          </template>

          <!-- Pontos de cada cliente (deslocados um pouco na vertical para não ficarem um em cima do outro). -->
          <span
            v-for="(ponto, i) in pontosDoGrupo(grupo)"
            :key="i"
            class="absolute w-1.5 h-1.5 -translate-x-1/2 rounded-full bg-blue-primary/45"
            :style="{ left: pos(ponto.valor), top: `${35 + deslocamento(i) * 30}%` }"
          ></span>

          <template v-if="grupo.quantidade >= MINIMO_PARA_CAIXA">
            <!-- Mediana: traço escuro e grosso, o primeiro lugar onde o olho deve bater. -->
            <span class="absolute top-[15%] h-[70%] w-1 -translate-x-1/2 rounded-sm bg-black-dark" :style="{ left: pos(grupo.mediana) }"></span>
            <!-- Média: losango. Longe da mediana = dados assimétricos. -->
            <span v-if="grupo.media <= escala.fim" class="absolute top-1/2 w-2.5 h-2.5 -translate-x-1/2 -translate-y-1/2 rotate-45 bg-white border-2 border-black-dark" :style="{ left: pos(grupo.media) }"></span>
          </template>
        </div>

        <!-- Atípicos: botões laranja (clicáveis e acessíveis pelo teclado). -->
        <div class="absolute inset-y-0 left-32 right-2 pointer-events-none">
          <button
            v-for="cliente in atipicosVisiveis(grupo)"
            :key="cliente.rotulo"
            type="button"
            class="pointer-events-auto absolute top-1/2 w-3.5 h-3.5 -translate-x-1/2 -translate-y-1/2 rounded-full bg-orange border-2 border-white shadow hover:scale-125 focus-visible:ring-2 focus-visible:ring-orange-dark outline-none transition-transform"
            :style="{ left: pos(cliente.valor) }"
            :aria-label="`${cliente.rotulo}: ${formatarMoeda(cliente.valor)}, atípico em ${grupo.nome}`"
            :title="`${cliente.rotulo}: ${formatarMoeda(cliente.valor)}`"
            @click="selecionado = { ...cliente, grupo }"
          ></button>
        </div>

        <!-- Dica (tooltip) traduzida para linguagem de negócio. -->
        <div
          v-if="ativo === grupo"
          class="absolute z-10 left-1/2 -translate-x-1/2 w-72 rounded-lg bg-black-dark text-white text-xs p-3 shadow-lg pointer-events-none"
          :class="indice < ordenados.length / 2 ? 'top-full mt-1' : 'bottom-full mb-1'"
          role="tooltip"
        >
          <p class="font-semibold">{{ grupo.nome }} <span class="text-black-light font-normal">· {{ grupo.quantidade }} {{ grupo.quantidade === 1 ? 'cliente' : 'clientes' }}</span></p>
          <p class="mt-1.5 text-black-light">Valor típico (mediana)</p>
          <p class="text-base font-bold">
            {{ formatarMoeda(grupo.mediana) }}
            <span class="text-xs font-normal" :class="grupo.mediana >= medianaGeral ? 'text-green' : 'text-orange'">{{ comparadoAoGeral(grupo) }}</span>
          </p>
          <template v-if="grupo.quantidade >= MINIMO_PARA_CAIXA">
            <p class="mt-1.5">Metade dos clientes fica entre {{ formatarMoeda(grupo.q1, true) }} e {{ formatarMoeda(grupo.q3, true) }}.</p>
            <p class="mt-1">Média: {{ formatarMoeda(grupo.media, true) }}</p>
            <p v-if="acima(grupo).length" class="mt-1.5 text-orange">
              {{ acima(grupo).length }} {{ acima(grupo).length === 1 ? 'atípico' : 'atípicos' }} acima de {{ formatarMoeda(grupo.limiteSuperior, true) }}.
            </p>
            <p v-if="abaixo(grupo).length" class="mt-1 text-orange">
              {{ abaixo(grupo).length }} {{ abaixo(grupo).length === 1 ? 'atípico' : 'atípicos' }} abaixo de {{ formatarMoeda(grupo.limiteInferior, true) }}.
            </p>
            <p v-if="grupo.atipicos.length" class="mt-1 text-black-light">Clique no ponto laranja para ver o cliente.</p>
          </template>
          <p v-else class="mt-1.5 text-black-light">Menos de {{ MINIMO_PARA_CAIXA }} clientes: só os pontos, sem caixa (quartis não são confiáveis).</p>
        </div>
      </div>

      <!-- Eixo do faturamento. -->
      <div class="flex mt-1" aria-hidden="true">
        <span class="w-32 shrink-0"></span>
        <div class="relative flex-1 h-5 mr-2 border-t border-blue-secondary">
          <span v-for="marca in marcas" :key="marca" class="absolute top-1 -translate-x-1/2 text-[11px] text-regular whitespace-nowrap" :style="{ left: pos(marca) }">
            {{ formatarMoeda(marca, true) }}
          </span>
        </div>
      </div>
    </div>

    <p v-if="ocultarAtipicos" class="mt-2 text-xs text-orange-dark">{{ totalAtipicos }} {{ totalAtipicos === 1 ? 'atípico oculto' : 'atípicos ocultos' }} para melhor visualização.</p>

    <!-- Legenda. -->
    <ul class="mt-4 flex flex-wrap gap-x-5 gap-y-1.5 text-xs text-regular" aria-hidden="true">
      <li><span class="inline-block w-5 h-3 mr-1.5 align-middle rounded-sm bg-blue-primary/20 border border-blue-primary/40"></span>Faixa típica (50% dos clientes)</li>
      <li><span class="inline-block w-1 h-3.5 mr-1.5 align-middle rounded-sm bg-black-dark"></span>Valor típico (mediana)</li>
      <li><span class="inline-block w-2 h-2 mr-1.5 align-middle rotate-45 border-2 border-black-dark"></span>Média</li>
      <li><span class="inline-block w-3 h-3 mr-1.5 align-middle rounded-full bg-orange"></span>Cliente fora da curva</li>
      <li><span class="inline-block w-4 mr-1.5 align-middle border-t-2 border-dashed border-black-light"></span>Mediana geral ({{ formatarMoeda(medianaGeral, true) }})</li>
    </ul>

    <!-- Detalhe do atípico clicado (drill-down). -->
    <div v-if="selecionado" class="mt-4 rounded-xl border border-orange/50 bg-orange/5 p-4 text-sm" role="status">
      <div class="flex items-start justify-between gap-4">
        <div>
          <p class="font-semibold text-black-dark">{{ selecionado.rotulo }}</p>
          <p class="mt-1">
            Faturamento de <strong>{{ formatarMoeda(selecionado.valor) }}</strong> em {{ selecionado.grupo.nome }}:
            {{ distanciaDoLimite(selecionado) }}
          </p>
          <p class="mt-1 text-xs text-regular">Atípico não quer dizer problema: pode ser um grande contrato ou uma oportunidade. Vale analisar este cliente individualmente.</p>
        </div>
        <button type="button" class="text-regular hover:text-black-dark text-lg leading-none" aria-label="Fechar detalhe do cliente" @click="selecionado = null">×</button>
      </div>
    </div>

    <!-- Mesmos números em tabela, para leitores de tela. -->
    <table class="sr-only">
      <caption>{{ descricao }}</caption>
      <thead>
        <tr>
          <th scope="col">Grupo</th><th scope="col">Clientes</th><th scope="col">Q1</th><th scope="col">Mediana</th>
          <th scope="col">Q3</th><th scope="col">Média</th><th scope="col">Atípicos</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="grupo in ordenados" :key="grupo.nome">
          <th scope="row">{{ grupo.nome }}</th>
          <td>{{ grupo.quantidade }}</td>
          <td>{{ formatarMoeda(grupo.q1) }}</td>
          <td>{{ formatarMoeda(grupo.mediana) }}</td>
          <td>{{ formatarMoeda(grupo.q3) }}</td>
          <td>{{ formatarMoeda(grupo.media) }}</td>
          <td>{{ grupo.atipicos.length ? grupo.atipicos.map(a => `${a.rotulo} (${formatarMoeda(a.valor)})`).join('; ') : 'Nenhum' }}</td>
        </tr>
      </tbody>
    </table>
  </figure>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { formatarMoeda } from '../../utils/formatadores'

// Mesmo limite do Python (analise.py, MINIMO_PARA_QUARTIS): abaixo disso, só pontos, sem caixa.
const MINIMO_PARA_CAIXA = 5

const props = defineProps({
  grupos: { type: Array, required: true }, // [{ nome, quantidade, q1, mediana, q3, media, bigodeInferior, bigodeSuperior, limiteSuperior, atipicos }]
  pontos: { type: Array, default: () => [] }, // [{ rotulo, valor, grupo }]: um por cliente
  medianaGeral: { type: Number, required: true },
  descricao: { type: String, required: true }
})

const ativo = ref(null) // Grupo com o mouse (ou o foco do teclado) em cima.
const selecionado = ref(null) // Atípico clicado.
const ocultarAtipicos = ref(false)

watch(() => props.grupos, () => { selecionado.value = null; ativo.value = null })

// Ordenados pela mediana, do maior para o menor: facilita comparar de olho.
const ordenados = computed(() => [...props.grupos].sort((a, b) => b.mediana - a.mediana))

const totalAtipicos = computed(() => props.grupos.reduce((soma, g) => soma + g.atipicos.length, 0))

// Escala começa em zero (faturamento nunca é negativo) e termina num número "redondo".
// Com "ocultar atípicos", vai só até o maior bigode: as caixas ficam maiores e mais fáceis de comparar.
const escala = computed(() => {
  const maiores = props.grupos.map(g => (ocultarAtipicos.value ? Math.max(g.bigodeSuperior, g.q3) : g.maximo ?? g.bigodeSuperior))
  const maximo = Math.max(...maiores, props.medianaGeral, 1)
  const passo = passoRedondo(maximo / 5)
  return { fim: Math.ceil(maximo / passo) * passo, passo }
})

function passoRedondo(valor) { // 1, 2 ou 5 vezes uma potência de 10. Ex.: 1.430.000 vira 2.000.000.
  const potencia = 10 ** Math.floor(Math.log10(valor))
  return [1, 2, 5, 10].map(m => m * potencia).find(p => p >= valor)
}

const marcas = computed(() => {
  const { fim, passo } = escala.value
  return Array.from({ length: Math.round(fim / passo) + 1 }, (_, i) => i * passo)
})

const pos = valor => `${(Math.min(valor, escala.value.fim) / escala.value.fim) * 100}%`
const larg = (de, ate) => `${((Math.min(ate, escala.value.fim) - de) / escala.value.fim) * 100}%`
const limitado = valor => Math.min(valor, escala.value.fim)

function pontosDoGrupo(grupo) { // Só os que não são atípicos (esses viram os botões laranja).
  const atipicos = new Set(grupo.atipicos.map(a => a.rotulo))
  return props.pontos.filter(p => p.grupo === grupo.nome && !atipicos.has(p.rotulo) && p.valor <= escala.value.fim)
}

const acima = grupo => grupo.atipicos.filter(a => a.valor > grupo.limiteSuperior)
const abaixo = grupo => grupo.atipicos.filter(a => a.valor < grupo.limiteInferior)

const atipicosVisiveis = grupo => (ocultarAtipicos.value ? [] : grupo.atipicos)

// Deslocamento vertical fixo (não aleatório, para não "pular" a cada atualização): de 0 a 1.
const deslocamento = i => ((i * 7) % 11) / 10

function comparadoAoGeral(grupo) {
  if (!props.medianaGeral) return ''
  const diferenca = Math.round(((grupo.mediana - props.medianaGeral) / props.medianaGeral) * 100)
  if (diferenca === 0) return 'igual à mediana geral'
  return `${diferenca > 0 ? '+' : ''}${diferenca}% vs. mediana geral`
}

function distanciaDoLimite({ valor, grupo }) {
  const limite = grupo.limiteSuperior
  if (valor > limite) {
    return `${Math.round(((valor - limite) / limite) * 100)}% acima do limite superior do grupo (${formatarMoeda(limite)}).`
  }
  return `abaixo do limite inferior do grupo (${formatarMoeda(grupo.limiteInferior)}).`
}

function resumoEmTexto(grupo) {
  const base = `${grupo.nome}, ${grupo.quantidade} clientes. Mediana ${formatarMoeda(grupo.mediana)}, ${comparadoAoGeral(grupo)}.`
  if (grupo.quantidade < MINIMO_PARA_CAIXA) return `${base} Poucos clientes: sem caixa.`
  return `${base} Metade entre ${formatarMoeda(grupo.q1)} e ${formatarMoeda(grupo.q3)}. ${grupo.atipicos.length} atípicos.`
}
</script>
