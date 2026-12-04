<!-- Diagnóstico gerencial: conclusões geradas a partir dos dados, em cartões de duas colunas.
     Cada uma diz o que foi identificado, o que significa e o que fazer (PartesDiagnostico.vue).
     A faixa colorida à esquerda mostra a prioridade (laranja = alta, azul = média, cinza = baixa). -->
<template>
  <ul class="grid grid-cols-1 md:grid-cols-2 gap-4">
    <li
      v-for="insight in insights"
      :key="insight.titulo"
      class="flex flex-col bg-white rounded-xl border border-blue-secondary/80 border-l-4 shadow-sm px-5 py-4"
      :class="COR_DA_PRIORIDADE[insight.prioridade]"
    >
      <p class="flex flex-wrap gap-2">
        <EtiquetaBase :cor="ETIQUETA_DA_PRIORIDADE[insight.prioridade]">Prioridade {{ insight.prioridade.toLowerCase() }}</EtiquetaBase>
        <EtiquetaBase>{{ insight.tipo }}</EtiquetaBase>
      </p>
      <h3 class="mt-3 font-semibold leading-snug">{{ insight.titulo }}</h3>
      <PartesDiagnostico :insight="insight" />
    </li>
  </ul>
</template>

<script setup>
import EtiquetaBase from '../ui/EtiquetaBase.vue'
import PartesDiagnostico from './PartesDiagnostico.vue'

defineProps({
  insights: { type: Array, required: true } // [{ titulo, descricao, significado, acao, tipo, prioridade }]
})

const COR_DA_PRIORIDADE = { // Cor da faixa da esquerda (border-l-4).
  Alta: 'border-l-orange',
  Média: 'border-l-blue-primary',
  Baixa: 'border-l-black-light'
}

const ETIQUETA_DA_PRIORIDADE = {
  Alta: 'bg-orange/15 text-orange-dark',
  Média: 'bg-blue-primary/10 text-blue-primary',
  Baixa: 'bg-surface text-regular border border-blue-secondary'
}
</script>
