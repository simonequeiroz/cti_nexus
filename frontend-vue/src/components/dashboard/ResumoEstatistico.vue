<!-- Estatísticas do faturamento, em cartões separados por assunto (antes era um cartão só, longo demais):
     1) Medidas da carteira + o que elas dizem · 2) Faturamento médio por grupo | Clientes fora da curva
     3) Boxplot por grupo + comparação · 4) Tabela por grupo + teste de normalidade.
     O botão Segmento/Nível vale para os cartões 2, 3 e 4. -->
<template>
  <div class="space-y-6">
    <!-- 1) Medidas da carteira. Cargas gravadas antes dos quartis existirem não têm esses números (é só liberar de novo). -->
    <CartaoPainel v-if="temQuartis" titulo="Medidas da carteira" descricao="Como o faturamento anual dos clientes filtrados se distribui, do menor ao maior.">
      <div class="p-6 grid grid-cols-1 xl:grid-cols-5 gap-8">
        <div class="xl:col-span-3 xl:self-center">
          <!-- Régua dos quartis: as 5 marcas ficam igualmente espaçadas (não em escala), porque o que importa é
               a ideia de que entre duas marcas seguidas sempre está 1/4 dos clientes. -->
          <figure>
            <figcaption class="sr-only">
              Régua do faturamento: mínimo {{ formatarMoeda(total.minimo) }}, Q1 {{ formatarMoeda(total.q1) }},
              mediana {{ formatarMoeda(total.mediana) }}, Q3 {{ formatarMoeda(total.q3) }}, máximo {{ formatarMoeda(total.maximo) }}.
              Entre duas marcas seguidas estão 25% dos clientes.
            </figcaption>
            <div aria-hidden="true">
              <div class="grid grid-cols-5 text-center">
                <p v-for="marca in REGUA" :key="marca.chave" class="text-[11px] font-mono uppercase tracking-wider" :class="marca.chave === 'mediana' ? 'text-black-dark font-semibold' : 'text-regular'">
                  {{ marca.rotulo }}
                </p>
              </div>

              <div class="relative h-8 mt-2">
                <!-- Barra em 4 trechos: os dois do meio (a faixa central, de Q1 a Q3) em azul forte. -->
                <div class="absolute top-1/2 -translate-y-1/2 left-[10%] right-[10%] flex h-2.5 rounded-full overflow-hidden">
                  <span class="flex-1 bg-blue-secondary"></span>
                  <span class="flex-1 bg-blue-primary/80 border-r border-white"></span>
                  <span class="flex-1 bg-blue-primary/80"></span>
                  <span class="flex-1 bg-blue-secondary"></span>
                </div>
                <div class="relative grid grid-cols-5 h-full items-center justify-items-center">
                  <span
                    v-for="marca in REGUA"
                    :key="marca.chave"
                    class="rounded-full bg-white"
                    :class="marca.chave === 'mediana' ? 'w-5 h-5 border-[5px] border-black-dark' : 'w-4 h-4 border-4 border-blue-primary'"
                  ></span>
                </div>
              </div>

              <div class="grid grid-cols-5 text-center mt-2">
                <div v-for="marca in REGUA" :key="marca.chave" class="px-1">
                  <p class="font-display font-bold text-sm sm:text-lg 2xl:text-xl leading-tight whitespace-nowrap">{{ formatarMoeda(total[marca.chave], true) }}</p>
                  <p class="mt-0.5 text-[11px] text-regular tabular-nums">{{ formatarMoeda(total[marca.chave]) }}</p>
                </div>
              </div>

              <!-- O que há entre as marcas. -->
              <div class="mx-[10%] mt-4 grid grid-cols-4 text-center text-[11px] text-regular">
                <p>25% dos clientes</p>
                <p class="col-span-2 rounded-md bg-blue-primary/10 text-blue-primary font-semibold py-1">
                  Faixa central: 50% dos clientes
                </p>
                <p>25% dos clientes</p>
              </div>
            </div>
          </figure>

          <!-- Medidas de dispersão, cada uma com a explicação no próprio cartão. -->
          <dl class="mt-6 grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div v-for="medida in medidasDeDispersao" :key="medida.rotulo" class="rounded-xl border border-blue-secondary/80 p-4">
              <dt class="text-[11px] font-mono uppercase tracking-wider text-regular">{{ medida.rotulo }}</dt>
              <dd class="mt-1 font-display font-bold text-xl">{{ medida.valor }}</dd>
              <dd class="mt-1 text-xs text-regular leading-snug">{{ medida.explicacao }}</dd>
            </div>
          </dl>
        </div>

        <!-- Interpretação escrita pelo Python (analise.py, leitura_da_distribuicao): uma frase por tópico, números em negrito. -->
        <div v-if="frasesDaLeitura.length" class="xl:col-span-2 rounded-xl bg-surface p-5">
          <h3 class="font-semibold text-black-dark">O que esses números dizem</h3>
          <ul class="mt-4 space-y-3 text-sm leading-relaxed">
            <li v-for="(frase, i) in frasesDaLeitura" :key="i" class="flex gap-3">
              <span class="mt-2 w-1.5 h-1.5 shrink-0 rounded-full bg-blue-primary" aria-hidden="true"></span>
              <span>
                <template v-for="(parte, j) in frase" :key="j">
                  <strong v-if="parte.destaque" class="font-semibold text-black-dark whitespace-nowrap">{{ parte.texto }}</strong>
                  <template v-else>{{ parte.texto }}</template>
                </template>
              </span>
            </li>
          </ul>
        </div>
      </div>
    </CartaoPainel>

    <!-- Escolha do agrupamento: vale para tudo daqui para baixo. -->
    <div class="flex flex-wrap items-center justify-between gap-3 rounded-xl bg-white border border-blue-secondary/80 px-5 py-3">
      <p class="text-sm"><span class="font-semibold">Comparar os grupos por</span> <span class="text-regular">— vale para os cartões abaixo</span></p>
      <div class="inline-flex rounded-lg border border-blue-secondary p-0.5 text-sm" role="group" aria-label="Comparar os grupos por">
        <button
          v-for="opcao in OPCOES"
          :key="opcao.valor"
          type="button"
          class="px-3 py-1.5 rounded-md font-medium transition-colors"
          :class="agrupamento === opcao.valor ? 'bg-blue-primary text-white' : 'text-regular hover:text-blue-primary'"
          :aria-pressed="agrupamento === opcao.valor"
          @click="agrupamento = opcao.valor"
        >
          {{ opcao.rotulo }}
        </button>
      </div>
    </div>

    <!-- 2) Média por grupo ao lado dos clientes fora da curva (alturas parecidas). -->
    <div class="grid grid-cols-1 gap-6" :class="{ 'lg:grid-cols-2': temQuartis }">
      <CartaoPainel :titulo="`Faturamento médio por ${nomeDoAgrupamento}`" descricao="Quanto fatura, em média, um cliente de cada grupo.">
        <div class="p-6">
          <GraficoBase
            :dados="dados"
            nome-serie="Faturamento médio"
            :descricao="`Faturamento médio anual por ${nomeDoAgrupamento}`"
            titulo-y="Faturamento médio"
            :formatar-valor="valor => formatarMoeda(valor, true)"
            :formatar-eixo="valor => formatarMoeda(valor, true)"
            :cores="linhas.map(l => l.cor)"
          />
        </div>
      </CartaoPainel>

      <CartaoPainel v-if="temQuartis" titulo="Clientes fora da curva" descricao="Regra de Tukey, comparando com a carteira toda.">
        <div class="p-6">
          <dl class="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div class="rounded-lg bg-surface px-4 py-3">
              <dt class="text-xs text-regular">Limite inferior <span class="whitespace-nowrap">(Q1 − 1,5 × IQR)</span></dt>
              <dd class="mt-0.5 font-display font-bold text-lg tabular-nums">{{ formatarMoeda(limites.inferior) }}</dd>
            </div>
            <div class="rounded-lg bg-surface px-4 py-3">
              <dt class="text-xs text-regular">Limite superior <span class="whitespace-nowrap">(Q3 + 1,5 × IQR)</span></dt>
              <dd class="mt-0.5 font-display font-bold text-lg tabular-nums">{{ formatarMoeda(limites.superior) }}</dd>
            </div>
          </dl>
          <p v-if="limites.inferior < 0" class="mt-2 text-xs text-regular">
            O limite inferior é negativo: como não existe faturamento negativo, nenhum cliente pode ser atípico para baixo.
          </p>

          <ul v-if="total.atipicos.length" class="mt-5 space-y-2">
            <li v-for="cliente in total.atipicos" :key="cliente.rotulo" class="flex flex-wrap items-center justify-between gap-x-4 gap-y-1 rounded-lg border border-orange/40 bg-orange/5 px-4 py-2.5">
              <span class="flex items-center gap-2.5 font-medium">
                <span class="w-2.5 h-2.5 rounded-full bg-orange" aria-hidden="true"></span>{{ cliente.rotulo }}
              </span>
              <span class="text-sm tabular-nums whitespace-nowrap">{{ formatarMoeda(cliente.valor) }}
                <span class="ml-1 text-xs font-semibold text-orange-dark">{{ cliente.valor > limites.superior ? 'acima' : 'abaixo' }}</span>
              </span>
            </li>
          </ul>
          <p v-else class="mt-5 text-sm">Nenhum: todos os clientes estão dentro dos limites.</p>
          <p class="mt-4 text-xs text-regular">
            Atípico não quer dizer problema: pode ser um grande contrato ou uma oportunidade. O sistema só sinaliza para análise.
          </p>
        </div>
      </CartaoPainel>
    </div>

    <!-- 3) Boxplot por grupo + comparação em quadros (texto escrito pelo Python). Cargas antigas, sem bigodes, não mostram. -->
    <CartaoPainel
      v-if="temBoxplot"
      :titulo="`Faturamento por ${nomeDoAgrupamento} (boxplot)`"
      :descricao="`Onde está a maioria dos clientes de cada grupo, o valor típico e quem está fora da curva dentro do próprio ${nomeDoAgrupamento}.`"
    >
      <div class="p-6">
        <GraficoBoxplot
          :grupos="linhas"
          :pontos="pontosDoAgrupamento"
          :mediana-geral="resumo.total.mediana"
          :descricao="`Boxplot do faturamento anual por ${nomeDoAgrupamento}`"
        />
        <p class="mt-3 text-xs text-regular">
          Aqui o cliente é atípico <strong>comparado ao próprio {{ nomeDoAgrupamento }}</strong>; por isso pode ser diferente
          do cartão "Clientes fora da curva", que compara com a carteira toda.
        </p>
      </div>
      <ul v-if="comparacao.length" class="px-6 pb-6 grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-3">
        <li v-for="item in comparacao" :key="item.texto" class="rounded-xl border border-blue-secondary/80 bg-surface/60 px-4 py-3">
          <p v-if="item.titulo" class="text-xs font-semibold uppercase tracking-wide text-blue-primary">{{ item.titulo }}</p>
          <p class="mt-1 text-sm leading-relaxed">{{ item.texto }}</p>
        </li>
      </ul>
    </CartaoPainel>

    <!-- 4) Tabela por grupo + teste de normalidade (Shapiro-Wilk). -->
    <CartaoPainel :titulo="`Estatísticas por ${nomeDoAgrupamento}`" descricao="Os mesmos números em tabela, para comparar e conferir.">
      <TabelaDados legenda="Estatísticas do faturamento anual por grupo" :colunas="COLUNAS">
        <tr v-for="linha in [...linhas, total]" :key="linha.nome" :class="{ 'bg-surface font-semibold': linha === total }">
          <th scope="row" class="px-4 py-3 pl-6 text-left font-medium whitespace-nowrap">
            <span class="inline-block w-2.5 h-2.5 rounded-full mr-2 align-middle" :style="{ backgroundColor: linha.cor }" aria-hidden="true"></span>{{ linha.nome }}
          </th>
          <td class="px-4 py-3 text-right tabular-nums">{{ linha.quantidade }}</td>
          <td class="px-4 py-3 text-right tabular-nums whitespace-nowrap">{{ formatarMoeda(linha.media, true) }}</td>
          <td class="px-4 py-3 text-right tabular-nums whitespace-nowrap">{{ formatarMoeda(linha.mediana, true) }}</td>
          <td class="px-4 py-3 text-right tabular-nums whitespace-nowrap" :class="{ 'pr-6': !temQuartis }">{{ formatarMoeda(linha.desvioPadrao, true) }}</td>
          <template v-if="temQuartis">
            <td class="px-4 py-3 text-right tabular-nums whitespace-nowrap">{{ formatarPercentual(linha.coeficienteVariacao) }}</td>
            <td class="px-4 py-3 text-right tabular-nums whitespace-nowrap">{{ formatarMoeda(linha.q1, true) }}</td>
            <td class="px-4 py-3 text-right tabular-nums whitespace-nowrap">{{ formatarMoeda(linha.q3, true) }}</td>
            <td class="px-4 py-3 pr-6 text-right tabular-nums whitespace-nowrap">{{ formatarMoeda(linha.amplitude, true) }}</td>
          </template>
        </tr>
      </TabelaDados>

      <!-- Shapiro-Wilk. Some em cargas antigas (antes do teste existir) ou com menos de 3 clientes. -->
      <ResultadoTeste v-if="normalidade?.pergunta" :resultado="normalidade" />
    </CartaoPainel>
  </div>
</template>

<script setup>
// Todas as estatísticas (média, mediana, desvio, CV, quartis, amplitude, atípicos) vêm prontas do Python (analise.py): o componente só mostra.
import { ref, computed } from 'vue'
import CartaoPainel from '../ui/CartaoPainel.vue'
import TabelaDados from '../ui/TabelaDados.vue'
import GraficoBase from './GraficoBase.vue'
import ResultadoTeste from './ResultadoTeste.vue'
import GraficoBoxplot from './GraficoBoxplot.vue'
import { formatarMoeda, formatarPercentual } from '../../utils/formatadores'
import { corDoSegmento, CORES_NIVEL } from '../../constants/cores'

const props = defineProps({
  resumo: { type: Object, required: true }, // { segmento: [...], nivel: [...], total: {...} }, cada grupo com quantidade, media, mediana, desvioPadrao, coeficienteVariacao, minimo, q1, q3, maximo, amplitude, iqr e atipicos
  normalidade: { type: Object, default: null }, // Resultado do Shapiro-Wilk (ver ResultadoTeste.vue) ou null
  pontos: { type: Array, default: () => [] } // painel.dispersao: um item por cliente (rotulo, faturamento, segmento, nivel)
})

// Marcas da régua dos quartis (chave = campo do resumo do Python).
const REGUA = [
  { chave: 'minimo', rotulo: 'Mínimo' },
  { chave: 'q1', rotulo: 'Q1' },
  { chave: 'mediana', rotulo: 'Mediana' },
  { chave: 'q3', rotulo: 'Q3' },
  { chave: 'maximo', rotulo: 'Máximo' }
]

const OPCOES = [
  { rotulo: 'Segmento', valor: 'segmento' },
  { rotulo: 'Nível', valor: 'nivel_cliente' }
]

const COLUNAS_BASICAS = [
  { rotulo: 'Grupo' },
  { rotulo: 'Clientes', classe: 'text-right' },
  { rotulo: 'Média', classe: 'text-right' },
  { rotulo: 'Mediana', classe: 'text-right' },
  { rotulo: 'Desvio padrão', classe: 'text-right' }
]
const COLUNAS_QUARTIS = [
  { rotulo: 'CV', classe: 'text-right' }, // Coeficiente de variação: desvio padrão / média.
  { rotulo: 'Q1', classe: 'text-right' },
  { rotulo: 'Q3', classe: 'text-right' },
  { rotulo: 'Amplitude', classe: 'text-right pr-6' }
]

// Cargas antigas não têm quartis: a tabela volta às colunas de antes.
const temQuartis = computed(() => props.resumo.total?.q1 !== undefined)
const COLUNAS = computed(() => temQuartis.value
  ? [...COLUNAS_BASICAS, ...COLUNAS_QUARTIS]
  : COLUNAS_BASICAS.map((c, i, todas) => (i === todas.length - 1 ? { ...c, classe: 'text-right pr-6' } : c)))

const agrupamento = ref('segmento') // Estado local: por qual campo agrupar.
const nomeDoAgrupamento = computed(() => (agrupamento.value === 'nivel_cliente' ? 'nível' : 'segmento'))

const linhas = computed(() => {
  const porNivel = agrupamento.value === 'nivel_cliente'
  return (porNivel ? props.resumo.nivel : props.resumo.segmento).map(grupo => ({
    ...grupo,
    nome: porNivel ? `Nível ${grupo.nome}` : grupo.nome,
    cor: porNivel ? CORES_NIVEL[grupo.nome] : corDoSegmento(grupo.nome) // Mesma cor do grupo nos gráficos.
  }))
})

const total = computed(() => ({ ...props.resumo.total, nome: 'Carteira toda', cor: '#707070' }))

// Medidas de posição e dispersão da carteira (ou do filtro aplicado no topo do painel).
// Boxplot: só em cargas que já têm os bigodes (liberadas depois desta versão).
const temBoxplot = computed(() => props.resumo.total?.bigodeInferior !== undefined)

// Um ponto por cliente, com o nome do grupo igual ao das linhas (ex.: "Nível A").
const pontosDoAgrupamento = computed(() => {
  const porNivel = agrupamento.value === 'nivel_cliente'
  return props.pontos
    .filter(p => (porNivel ? p.nivel : p.segmento))
    .map(p => ({ rotulo: p.rotulo, valor: p.faturamento, grupo: porNivel ? `Nível ${p.nivel}` : p.segmento }))
})

// Frases do Python no formato "Título: texto" viram quadros com título. Sem esse formato, só o texto.
const comparacao = computed(() => {
  const frases = (agrupamento.value === 'nivel_cliente' ? props.resumo.comparacaoNivel : props.resumo.comparacaoSegmento) ?? []
  return frases.map(frase => {
    const corte = frase.indexOf(': ')
    return corte > 2 && corte <= 32
      ? { titulo: frase.slice(0, corte), texto: capitalizar(frase.slice(corte + 2)) }
      : { titulo: '', texto: frase }
  })
})

const capitalizar = texto => texto.charAt(0).toUpperCase() + texto.slice(1)

// Interpretação do Python vem num parágrafo só: aqui vira uma frase por tópico.
// Corta em ". " seguido de letra maiúscula ou número (o ponto de "R$ 1.470.000,00" não tem espaço depois).
const NUMERO_EM_DESTAQUE = /(-?R\$\s?[\d.]+,\d{2}|\d+(?:,\d+)?%)/
const frasesDaLeitura = computed(() => (props.resumo.leitura ?? '')
  .split(/(?<=\.)\s+(?=[A-ZÁÉÍÓÚÂÊÔÃÕÇ0-9])/)
  .filter(Boolean)
  .map(frase => frase.split(NUMERO_EM_DESTAQUE)
    .filter(Boolean)
    .map(texto => ({ texto, destaque: NUMERO_EM_DESTAQUE.test(texto) }))))

// Medidas de dispersão: valor + explicação em uma linha (substitui o glossário).
const medidasDeDispersao = computed(() => {
  const t = props.resumo.total
  const cv = t.coeficienteVariacao
  const nivelDoCv = cv <= 15 ? 'baixa' : cv <= 30 ? 'moderada' : 'elevada' // Mesmas faixas do Python.
  return [
    { rotulo: 'Amplitude', valor: formatarMoeda(t.amplitude, true), explicacao: 'Distância entre o menor e o maior faturamento.' },
    { rotulo: 'IQR (Q3 − Q1)', valor: formatarMoeda(t.iqr, true), explicacao: 'Largura da faixa central, onde estão 50% dos clientes.' },
    { rotulo: 'Coef. de variação', valor: formatarPercentual(cv), explicacao: `Desvio padrão ÷ média: variação ${nivelDoCv} entre os clientes.` }
  ]
})

// Limites de Tukey, calculados no Python. O inferior pode ser negativo e é mostrado assim, sem cortar em zero.
// Cargas liberadas antes desses campos existirem: refaz a mesma conta com os quartis gravados.
const limites = computed(() => {
  const { q1, q3, iqr, limiteInferior, limiteSuperior } = props.resumo.total
  return {
    inferior: limiteInferior ?? q1 - 1.5 * iqr,
    superior: limiteSuperior ?? q3 + 1.5 * iqr
  }
})

const dados = computed(() => linhas.value.map(l => ({ rotulo: l.nome, valor: l.media })))
</script>
