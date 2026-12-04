<!-- Diagnóstico gerencial: as três partes de uma conclusão (o que foi identificado, o que significa, o que fazer).
     Os textos vêm prontos do Python (insights.py). Cargas antigas, gravadas antes do diagnóstico, mostram só a descrição. -->
<template>
  <dl v-if="insight.significado || insight.acao" class="mt-2 space-y-2 text-sm leading-relaxed">
    <div>
      <dt class="text-[11px] font-mono uppercase tracking-wider text-regular">O que foi identificado</dt>
      <dd class="text-black-dark">{{ insight.descricao }}</dd>
    </div>
    <div v-if="insight.significado">
      <dt class="text-[11px] font-mono uppercase tracking-wider text-regular">O que significa</dt>
      <dd class="text-regular">{{ insight.significado }}</dd>
    </div>
    <div v-if="insight.acao">
      <dt class="text-[11px] font-mono uppercase tracking-wider text-regular">O que fazer</dt>
      <dd class="text-regular">{{ insight.acao }}</dd>
    </div>
  </dl>
  <p v-else class="mt-1 text-sm text-regular leading-relaxed">{{ insight.descricao }}</p>
</template>

<script setup>
defineProps({
  insight: { type: Object, required: true } // { titulo, descricao, significado?, acao?, tipo, prioridade }
})
</script>
