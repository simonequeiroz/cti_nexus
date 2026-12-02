<!-- Título de uma seção da página (ex.: "Faturamento" no Dashboard): posição ("Seção 4 de 5"), título, frase curta e espaço para ações.
     Separa a página em blocos de assunto, para o olho saber onde começa cada parte. -->
<template>
  <header class="mt-14 mb-5 flex flex-col md:flex-row md:items-end md:justify-between gap-3 border-b border-blue-secondary/70 pb-4">
    <div>
      <p class="text-xs font-mono uppercase tracking-wider text-blue-primary">{{ numero }}</p>
      <h2 :id="id" class="font-display font-bold text-2xl mt-1">{{ titulo }}</h2>
      <p v-if="descricao" class="text-sm text-regular mt-1 max-w-3xl">{{ descricao }}</p>
    </div>
    <slot />
  </header>
</template>

<script setup>
defineProps({
  numero: { type: String, default: '' }, // Posição da seção. Ex.: "Seção 2 de 5".
  titulo: { type: String, required: true },
  descricao: { type: String, default: '' },
  id: { type: String, default: undefined } // Para a <section> apontar com aria-labelledby.
})
</script>
