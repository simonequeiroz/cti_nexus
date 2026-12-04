<!-- Componente raiz: o RouterView mostra a tela do endereço atual (#/login, #/upload...). As rotas ficam em router/index.js. -->
<template>
  <RouterView />
</template>

<script setup>
// Mantém os serviços do Render acordados enquanto alguém usa o sistema. No plano gratuito eles "dormem"
// depois de 15 minutos sem pedidos, e acordar o Java, o Python e o banco juntos passa de 2 minutos.
// A cada 4 minutos, só com alguém logado e a aba visível, dá um toque no Python (pelo Java).
import { onMounted, onUnmounted } from 'vue'
import { useAutenticacaoStore } from './stores/autenticacaoStore'
import { acordarAnalise } from './services/uploadService'

const QUATRO_MINUTOS = 4 * 60 * 1000
const auth = useAutenticacaoStore()
let toque = null

onMounted(() => {
  toque = setInterval(() => {
    if (auth.estaAutenticado && document.visibilityState === 'visible') acordarAnalise()
  }, QUATRO_MINUTOS)
})
onUnmounted(() => clearInterval(toque))
</script>
