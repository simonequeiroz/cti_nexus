<!-- Carteira de cada consultor: barras deitadas empilhadas por nível A, B e C (aula "Dashboard Front e Back": porConsultor).
     Mostra quem tem a maior carteira e de que tamanho são os clientes de cada um (ex.: poucos clientes, mas quase todos A).
     Cargas antigas, gravadas antes da contagem por nível, aparecem em barras simples. -->
<template>
  <CartaoPainel :titulo="titulo" :descricao="descricao">
    <div class="p-6">
      <GraficoBase
        v-if="porNivel"
        tipo="barraEmpilhada"
        :dados="dadosEmpilhados"
        :series="SERIES_NIVEL"
        nome-serie="Total de clientes"
        descricao="Clientes de cada consultor, divididos por nível A, B e C"
        :formatar-valor="comFaturamento"
        :rodape="rodape"
      />
      <GraficoBase
        v-else
        tipo="barraHorizontal"
        :dados="dados"
        nome-serie="Clientes"
        descricao="Quantidade de clientes atendidos por cada consultor"
        :formatar-valor="comFaturamento"
      />
    </div>
  </CartaoPainel>
</template>

<script setup>
// Os números vêm prontos do Python (analise.py, _por_consultor): o componente só desenha.
import { computed } from 'vue'
import CartaoPainel from '../ui/CartaoPainel.vue'
import GraficoBase from './GraficoBase.vue'
import { formatarMoeda } from '../../utils/formatadores'
import { CORES_NIVEL } from '../../constants/cores'

const props = defineProps({
  // [{ nome, quantidade, faturamento, porNivel: { A, B, C } }], de quem tem mais clientes para quem tem menos
  consultores: { type: Array, default: () => [] }
})

// Mesmas cores da rosca "Clientes por nível": tom mais escuro = nível mais alto.
const SERIES_NIVEL = ['A', 'B', 'C'].map(nivel => ({ chave: nivel, nome: `Nível ${nivel}`, cor: CORES_NIVEL[nivel] }))

const porNivel = computed(() => props.consultores.length > 0 && props.consultores.every(c => c.porNivel))

const titulo = computed(() => (porNivel.value ? 'Carteira de cada consultor' : 'Clientes por consultor'))
const descricao = computed(() => (porNivel.value
  ? 'Quantos clientes cada consultor atende, por nível. Tom mais escuro = nível mais alto. A dica mostra o faturamento somado.'
  : 'Quantos clientes cada consultor atende. A dica de cada barra mostra o faturamento somado.'))

const dadosEmpilhados = computed(() => props.consultores.map(c => ({ rotulo: c.nome, valores: c.porNivel })))
const dados = computed(() => props.consultores.map(c => ({ rotulo: c.nome, valor: c.quantidade })))

// Dica da barra e tabela de leitura de tela. Ex.: "8 · faturamento R$ 31,9 mi".
// O GraficoBase entrega o valor e a posição da barra; pela posição achamos o consultor e o faturamento dele.
function comFaturamento(valor, indice) {
  const consultor = props.consultores[indice]
  return consultor ? `${valor} · faturamento ${formatarMoeda(consultor.faturamento, true)}` : String(valor)
}

// Última linha da dica das barras empilhadas. Ex.: "Total: 8 clientes · faturamento R$ 31,9 mi".
function rodape(indice) {
  const consultor = props.consultores[indice]
  if (!consultor) return ''
  return `Total: ${consultor.quantidade} ${consultor.quantidade === 1 ? 'cliente' : 'clientes'} · faturamento ${formatarMoeda(consultor.faturamento, true)}`
}
</script>
