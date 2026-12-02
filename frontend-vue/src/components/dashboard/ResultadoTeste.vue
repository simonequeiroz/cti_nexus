<!-- Resultado de um teste estatístico (Shapiro-Wilk, Qui-quadrado ou Correlação), calculado no Python (analise.py).
     Usado embaixo dos gráficos: a resposta em destaque (etiqueta), a conclusão em português simples e,
     recolhidos em "Ver números do teste", os números para quem quiser conferir. -->
<template>
  <div class="px-6 py-4 border-t border-blue-secondary/60 bg-surface/60">
    <p class="text-[11px] font-mono uppercase tracking-wider text-regular">Teste estatístico · {{ resultado.teste }}</p>
    <div class="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1.5">
      <p class="font-semibold">{{ resultado.pergunta }}</p>
      <span class="text-xs font-semibold px-2.5 py-1 rounded-full whitespace-nowrap" :class="corDaResposta">{{ resultado.resposta }}</span>
    </div>
    <p class="mt-2 text-sm leading-relaxed">{{ resultado.conclusao }}</p>
    <details class="mt-2 text-xs text-regular">
      <summary class="cursor-pointer select-none text-blue-primary font-medium hover:underline w-fit">Ver números do teste</summary>
      <p class="mt-1.5 leading-relaxed">{{ resultado.detalhe }}</p>
    </details>
  </div>
</template>

<script setup>
import { computed } from 'vue'

// O texto já vem pronto do Python (teste, pergunta, resposta, conclusao, detalhe): o componente só mostra.
const props = defineProps({
  resultado: { type: Object, required: true } // { teste, pergunta, resposta, conclusao, detalhe, ... }
})

// "Sim" (há evidência) em azul; qualquer outra resposta ("Não", "Sem evidência"...) em cinza neutro.
const corDaResposta = computed(() => (props.resultado.resposta === 'Sim'
  ? 'bg-blue-primary/10 text-blue-primary'
  : 'bg-white text-regular border border-blue-secondary'))
</script>
