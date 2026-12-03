# CTI Nexus · Front-end (frontend-vue)

Interface web do CTI Nexus, feita em **Vue 3**. É a camada que o usuário vê: login e pedido de acesso, leitura e validação da planilha `.xlsx` **no navegador**, correção das linhas com erro, relatório de qualidade, painel com gráficos e gestão de contas.

| | Endereço |
|---|---|
| Produção (Vercel) | https://cti-nexus.vercel.app |
| Local | http://localhost:5173 |

> Usuários de demonstração (senha `123456`): `admin@ctinexus.com`, `analista@ctinexus.com` e `gestor@ctinexus.com`.

---

## Sumário

1. [Stack](#stack)
2. [O que esta camada faz](#o-que-esta-camada-faz)
3. [O que esta camada não faz](#o-que-esta-camada-não-faz)
4. [Estrutura de pastas](#estrutura-de-pastas)
5. [Fluxo de dados: View → Store → Service → API](#fluxo-de-dados-view--store--service--api)
6. [Princípios aplicados](#princípios-aplicados)
7. [Mapa de arquivos por domínio](#mapa-de-arquivos-por-domínio)
8. [Configuração e execução](#configuração-e-execução)
9. [Testes](#testes)

---

## Stack

| Tecnologia | Versão | Uso no projeto |
|---|---|---|
| **Vue 3** (Composition API) | 3.5 | Telas e componentes com `<script setup>`, `ref`, `computed` e `watch` |
| **Vite** | 8 | Servidor de desenvolvimento e build de produção |
| **Pinia** | 4 | Estado centralizado: login, planilha em validação e usuários |
| **Vue Router** | 5 | Rotas com `createWebHashHistory` e guarda de permissão (`beforeEach`) |
| **Axios** | 1.x | Chamadas HTTP à API Spring, com o token JWT incluído automaticamente |
| **Tailwind CSS** | 4 | Estilo com classes utilitárias; cores e fontes do tema em `style.css` (`@theme`) |
| **Chart.js** | 4 | Gráficos do painel, todos montados pelo componente `GraficoBase.vue` |
| **SheetJS (xlsx)** | 0.20.3 | Lê `.xlsx`, `.xls` e `.csv` no navegador |
| **Vitest** | 5 | Testes das regras (validação, stores, leitura da planilha) |

---

## O que esta camada faz

| Função | Onde |
|---|---|
| **Login, pedido de acesso e troca de senha** | `PaginaLogin`, `PaginaCadastro`, `PaginaTrocarSenha` + `autenticacaoStore` |
| **Ler a planilha** `.xlsx`/`.xls`/`.csv` (até 5 MB e 20.000 linhas), escolher a aba e conferir as colunas obrigatórias | `PaginaUpload` + `utils/leituraPlanilha.js` |
| **Validar e padronizar cada linha** (código, nome, consultor, segmento, nível, faturamento, serviços, data, cidade/UF, e-mail) e mostrar os erros por linha e por campo | `utils/validacao.js` + `utils/normalizacao.js` + `uploadStore` |
| **Corrigir as linhas com erro** na própria tela e revalidar | `PaginaValidacao` |
| **Relatório de qualidade:** erros por tipo e por campo, ajustes automáticos, exportação em CSV | `PaginaRelatorio` |
| **Enviar só as linhas válidas** para a API (`POST /api/uploads/validadas`) | `uploadStore.liberarParaPainel` → `uploadService` |
| **Painel:** indicadores, 8 gráficos (7 em Chart.js e o boxplot), medidas de posição (quartis, amplitude, CV), boxplot, clientes atípicos, testes estatísticos e insights, com filtro por segmento e nível | `PaginaDashboard` + `components/dashboard/` |
| **Gestão de contas** (só administrador): aprovar pedidos, editar, desativar, definir senha temporária | `PaginaUsuarios` + `usuariosStore` |
| **Mostrar cada tela só para quem tem permissão** | `router/index.js` + `constants/permissoes.js` |

---

## O que esta camada não faz

- **Não acessa o banco de dados.** O front só conversa com a API Spring, por HTTP. Ele não tem usuário nem senha do Neon, e nenhuma credencial de banco chega ao navegador, porque tudo o que vai para o navegador pode ser lido por qualquer pessoa.
- **Não calcula as estatísticas do painel.** Média, mediana, desvio padrão, testes e insights são feitos no Python e chegam prontos pela API. O `utils/estatistica.js` só conta erros para o relatório de qualidade.
- **Não é a validação definitiva.** A validação no front existe para a **usabilidade**: mostra o erro na hora, antes de enviar, e deixa corrigir na própria tela. Mas qualquer pessoa pode mudar o JavaScript no navegador ou chamar a API direto, sem passar pela tela. Por isso o back-end **valida tudo de novo** com as mesmas regras ([backend-java/README.md](../backend-java/README.md#validação-no-servidor)). O mesmo vale para as permissões: esconder um botão ou uma rota no front é conforto; quem protege o dado é o Spring.

---

## Estrutura de pastas

```text
frontend-vue/
├── index.html              # página única onde o Vue monta o app
├── vite.config.js          # plugins do Vue e do Tailwind
├── .env.example            # VITE_API_URL (endereço da API)
├── public/                 # modelo-clientes.xlsx e teste-clientes.xlsx (baixados pela tela)
├── scripts/
│   └── gerarPlanilhas.js   # gera as planilhas de exemplo (npm run planilhas)
└── src/
    ├── main.js             # cria o app e liga Pinia e Router
    ├── App.vue             # casca do app: <RouterView />
    ├── style.css           # Tailwind + tema (@theme: cores, fontes)
    ├── router/             # rotas e guarda de permissão
    ├── views/              # uma tela por rota (Pagina*.vue)
    ├── components/         # pedaços das telas, separados por domínio
    │   ├── ui/             #   peças genéricas: botão, campo, tabela, paginação...
    │   ├── layout/         #   cabeçalho, menu lateral, trilha das etapas
    │   ├── inicio/         #   seções da página inicial
    │   ├── login/          #   formulários de login, pedido de acesso e troca de senha
    │   ├── upload/         #   área de soltar arquivo, detalhes, prévia, histórico
    │   ├── validacao/      #   linha com erro, registro de alterações, liberação
    │   ├── relatorio/      #   resumo e tabelas do relatório de qualidade
    │   ├── dashboard/      #   gráficos, filtros, indicadores, testes e insights
    │   └── usuarios/       #   tabela, formulário e pedidos de acesso/senha
    ├── stores/             # estado global com Pinia
    ├── services/           # chamadas à API (axios)
    ├── utils/              # funções puras: leitura, validação, formatação
    ├── constants/          # regras fixas: colunas, segmentos, permissões, cores
    └── composables/        # lógica reutilizável com estado (useMenuLateral)
```

---

## Fluxo de dados: View → Store → Service → API

Cada camada tem um papel e só chama a de baixo. A tela nunca chama o axios direto.

```mermaid
flowchart LR
    V["View / Component<br/>(PaginaUpload.vue)"] -->|"chama uma action"| S["Store Pinia<br/>(uploadStore)"]
    S -->|"regras puras"| U["utils/<br/>leituraPlanilha, validacao"]
    S -->|"pede os dados"| SV["Service<br/>(uploadService)"]
    SV -->|"api.post + Bearer token"| AX["api.js<br/>(axios)"]
    AX -->|"HTTP + JSON"| API["API Spring<br/>/api/uploads/validadas"]
    API -->|"resposta"| AX
    AX --> SV --> S
    S -->|"estado reativo"| V
```

Exemplo do envio de planilha:

1. **View:** o usuário solta o arquivo em `AreaSoltarArquivo.vue`. A `PaginaUpload` chama `uploadStore.processarArquivo(arquivo)`.
2. **Store + utils:** a store lê o arquivo (`leituraPlanilha.js`), valida cada linha (`validacao.js`) e guarda o resultado. Os getters (`quantidadeValidas`, `percentualValido`, `errosPorCampo`...) atualizam a tela sozinhos.
3. **Service:** ao liberar, `uploadStore.liberarParaPainel()` chama `uploadService.enviarClientesValidados(pedido)`, que faz `api.post('/uploads/validadas', pedido)`.
4. **api.js:** o interceptor de ida coloca `Authorization: Bearer <token>`. O de volta, se receber `401` com alguém logado (token vencido ou conta desativada), sai da conta e volta ao login.
5. **API:** o Spring valida de novo, envia ao Python e responde `201`. A store guarda o resultado e a tela mostra o painel.

---

## Princípios aplicados

- **Separação de responsabilidades:** a tela mostra; a store guarda o estado e orquestra; o service conversa com a API; as regras ficam em `utils/` como **funções puras** (recebem dados, devolvem resultado, sem Vue nem Pinia). Por isso as regras são testadas sem abrir o navegador.
- **Componentização:** cada tela (`views/`) é montada com componentes pequenos e reutilizáveis. As peças genéricas ficam em `components/ui/` (`BotaoBase`, `CampoTexto`, `TabelaDados`, `Paginacao`...), e os 7 gráficos em Chart.js usam o mesmo `GraficoBase.vue`, que cria e destrói o Chart.js.
- **Estado centralizado (Pinia):** quem está logado, a planilha em validação e a lista de usuários ficam numa store. Assim, a planilha carregada no Upload continua disponível na Validação, no Relatório e no Painel, sem passar dados de tela em tela.
- **Permissão, não papel:** telas e botões perguntam `auth.pode('corrigir_dados')`, nunca "é analista?". As listas de `constants/permissoes.js` usam os mesmos códigos do `Papel.java`.
- **Configuração fora do código:** o endereço da API vem de `VITE_API_URL`. O mesmo código roda no PC e na Vercel.
- **Sessão no `sessionStorage`:** o token fica só até a aba ser fechada.

---

## Mapa de arquivos por domínio

**Autenticação e sessão**

| Arquivo | Papel |
|---|---|
| `views/PaginaLogin.vue`, `PaginaCadastro.vue`, `PaginaTrocarSenha.vue` | Telas de entrada |
| `components/login/*` | Formulários de login, pedido de acesso e troca de senha |
| `stores/autenticacaoStore.js` | `usuario`, `estaAutenticado`, `pode()`, `login`, `logout`, `trocarSenha`... |
| `services/autenticacaoService.js` | `/auth/login`, `/auth/cadastro`, `/auth/me`, `/auth/esqueci-senha`, `/auth/trocar-senha` |
| `constants/permissoes.js` | Papéis e permissões (RBAC) |
| `router/index.js` | Rotas e guarda `beforeEach` |

**Planilha: upload, validação e relatório**

| Arquivo | Papel |
|---|---|
| `views/PaginaUpload.vue`, `PaginaValidacao.vue`, `PaginaRelatorio.vue` | As três etapas da planilha |
| `components/upload/*`, `validacao/*`, `relatorio/*` | Área de arquivo, linha com erro, tabelas e resumos |
| `stores/uploadStore.js` | `processarArquivo`, `validarDados`, `corrigirCampo`, `revalidar`, `liberarParaPainel`, `carregarPainel` |
| `services/uploadService.js` | `/uploads/validadas` e `/clientes/codigos` |
| `utils/leituraPlanilha.js` | Lê o arquivo, escolhe a aba e confere as colunas |
| `utils/validacao.js` + `utils/normalizacao.js` | Regras de validação e padronização de cada campo |
| `utils/estatistica.js` · `utils/exportarCsv.js` | Contagens do relatório e exportação em CSV |
| `constants/validacao.js` | Colunas obrigatórias, segmentos, níveis e limites do arquivo |

**Painel**

| Arquivo | Papel |
|---|---|
| `views/PaginaDashboard.vue` | Monta o painel com filtros, indicadores, gráficos e insights |
| `components/dashboard/GraficoBase.vue` | Cria o Chart.js; usado pelos 7 gráficos em Chart.js (`GraficoSegmento`, `GraficoNivel`, `GraficoFaturamento`, `GraficoContratacoes`, `GraficoServicos`, `GraficoDispersao` e `GraficoConsultores`) |
| `components/dashboard/GraficoBoxplot.vue` | Boxplot horizontal desenhado com HTML e CSS (o Chart.js não tem esse tipo): ordenado pela mediana, dica em linguagem de negócio, atípicos clicáveis, opção de ocultar atípicos e tabela para leitores de tela |
| `components/dashboard/ResumoEstatistico.vue` | Régua dos quartis com amplitude, IQR e CV, clientes fora da curva (carteira toda), boxplot e tabela por grupo |
| `components/dashboard/ResultadoTeste.vue`, `ListaInsights.vue`, `DestaquesInsights.vue`, `FiltrosDashboard.vue` | Indicadores, testes estatísticos, conclusões e filtros |
| `services/dashboardService.js` | `buscarPainel(segmento, nivel)` e `listarCargas()` |
| `constants/cores.js` | Cores fixas por segmento e nível, testadas para daltonismo |

**Usuários (administrador)**

| Arquivo | Papel |
|---|---|
| `views/PaginaUsuarios.vue` + `components/usuarios/*` | Tabela, formulário, pedidos de acesso e de nova senha |
| `stores/usuariosStore.js` · `services/usuariosService.js` | Estado e chamadas a `/admin/usuarios` |
| `utils/validacaoUsuario.js` · `utils/usuarioApi.js` | Regras do formulário e conversão do formato da API |

**Base**

| Arquivo | Papel |
|---|---|
| `services/api.js` | Axios com `baseURL`, timeout de 30 s e interceptors do token e do `401` |
| `services/apiFalsa.js` | Imita a API **só nos testes** (`vi.mock`) |
| `components/layout/*` · `components/ui/*` | Layout do sistema e peças genéricas |
| `composables/useMenuLateral.js` | Lembra se o menu lateral está recolhido |
| `utils/formatadores.js` | Números, moeda e datas no formato brasileiro |

---

## Configuração e execução

**Pré-requisito:** Node.js 20 ou mais novo.

```bash
npm install
cp .env.example .env        # VITE_API_URL=http://localhost:8080/api
npm run dev                 # http://localhost:5173
```

Sem o `.env`, o front usa `http://localhost:8080/api`. O back-end Spring (e o Python, para enviar planilhas) precisa estar ligado: veja a ordem no [README da raiz](../README.md).

| Comando | O que faz |
|---|---|
| `npm run dev` | Servidor de desenvolvimento com recarga automática |
| `npm run build` | Gera a versão de produção em `dist/` |
| `npm run preview` | Abre o `dist/` localmente |
| `npm test` | Roda os testes (Vitest) |
| `npm run planilhas` | Gera as planilhas de exemplo em `public/` |

**Produção (Vercel):** a Vercel roda `npm run build` na pasta `frontend-vue` e publica o `dist/`. A variável `VITE_API_URL` fica no painel da Vercel, apontando para `https://cti-nexus-api.onrender.com/api`. Como as rotas usam `#` (ex.: `/#/upload`), não é preciso configurar redirecionamento. Passo a passo: [docs/DEPLOY.md](../docs/DEPLOY.md).

---

## Testes

```bash
npm test
```

São 83 testes, sem back-end ligado (a API é trocada pela `apiFalsa.js`):

| Arquivo | O que cobre |
|---|---|
| `utils/validacao.test.js` | Regras de cada campo, padronização e códigos repetidos |
| `utils/leituraPlanilha.test.js` · `planilhasPublicas.test.js` | Leitura de `.xlsx`/`.csv`, colunas obrigatórias e as planilhas de `public/` |
| `utils/estatistica.test.js` · `formatadores.test.js` · `validacaoUsuario.test.js` | Contagens, formatação e formulário de usuário |
| `stores/uploadStore.test.js` · `usuariosStore.test.js` | Fluxo da planilha e gestão de usuários |
| `constants/permissoes.test.js` | Permissões de cada papel |
