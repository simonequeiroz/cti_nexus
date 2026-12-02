# CTI Nexus — Relatório do Projeto Integrador II

Projeto Integrador II · Tecnologia em Análise e Desenvolvimento de Sistemas · SENAI "Roberto Mange" · 2026
Trabalho **individual** de **Simone Queiroz** · Desafio "Sistema CTI Insights", da empresa parceira Provedor CTI

Sistema publicado: https://cti-nexus.vercel.app · Como executar: [README](../README.md#-como-executar) · Publicação: [DEPLOY.md](DEPLOY.md)

---

## 1. Problemática

A Provedor CTI controla a carteira de clientes em planilhas Excel preenchidas à mão por pessoas diferentes. Cada linha traz o consultor, o cliente (código interno), o segmento, o nível A/B/C, o faturamento anual e os serviços contratados.

Esses dados são só operacionais e têm dois problemas:

- **Inconsistência:** a mesma informação aparece escrita de várias formas ("IND.", "Industria", "INDUSTRIA"), além de campos em branco, maiúsculas misturadas, códigos repetidos e valores em formatos diferentes ("R$ 250.000,00" e 250000).
- **Nenhuma análise:** não há como ver quais segmentos concentram mais clientes, quais serviços são mais contratados ou qual é o perfil da carteira por nível.

**Pergunta-guia:** como transformar a planilha Excel da CTI em um sistema web que trata os dados automaticamente e mostra insights estratégicos?

## 2. Hipóteses e o que o projeto mostrou

| Hipótese | Resultado no CTI Nexus |
|---|---|
| É possível padronizar automaticamente planilhas preenchidas de forma inconsistente, com rotinas em Python | **Confirmada.** "IND.", "industria" e "INDUSTRIA" viram "Indústria"; nomes, UF, nível, moeda, datas e listas de serviços são padronizados. A padronização acontece em três camadas: no navegador (para o usuário ver e corrigir), no Java (conferência) e no Python com Pandas (limpeza final). |
| Um sistema web com upload e gráficos automáticos substitui a análise manual | **Confirmada para o escopo testado.** Do envio ao painel calculado leva cerca de 1 segundo. O painel traz indicadores, 8 gráficos, medidas de posição (quartis, amplitude, IQR e coeficiente de variação), boxplot por segmento e nível, lista de clientes atípicos, tabela de estatísticas e conclusões em texto. |
| Cruzando segmento, nível e faturamento aparecem padrões antes invisíveis | **Confirmada, com ressalvas.** O painel cruza segmento × nível (teste qui-quadrado), faturamento × nº de serviços (correlação de Pearson) e faturamento por segmento e por nível. Com a base de exemplo (36 linhas, 32 clientes válidos), os testes têm pouca força estatística (veja a seção 8). Resultado com essa base: correlação forte entre faturamento e nº de serviços (r = 0,79, p < 0,0001), que mostra associação e não causa; e nenhuma evidência suficiente de associação entre segmento e nível (qui-quadrado: χ² = 17,27, 10 graus de liberdade, p-valor por permutação = 0,0577). |
| A solução pode ser publicada usando só ferramentas gratuitas | **Confirmada.** Vercel, Render e Neon, todos no plano gratuito. |

## 3. Solução

O CTI Nexus é um sistema web que recebe a planilha, mostra os erros linha a linha, permite corrigir na tela e, depois da liberação, grava tudo no banco e mostra o painel.

```text
Planilha → Vue (lê, padroniza, valida) → Java/Spring Boot (confere de novo)
        → Python/FastAPI + Pandas (limpa, calcula, gera insights) → PostgreSQL (Neon)
        → Java lê o painel pronto → Vue desenha com Chart.js
```

| Disciplina | Onde aparece no projeto |
|---|---|
| Frameworks Front-end | Vue 3 + Vite, Tailwind CSS v4, Vue Router (rotas protegidas por papel), Pinia (state, getters, actions), Axios com token JWT, Chart.js; telas responsivas (menu mobile, grades `sm`/`md`/`lg`) |
| Desenvolvimento Back-end | Spring Boot, Spring Security + JWT, BCrypt; DTO com Jakarta Validation (`ClienteDTO`), Service com as regras do lote (`ClienteValidacaoService`), tratamento global de erros (`TratadorDeErros`), API REST com 201/400/401/403/404 |
| Ciência de Dados | Pandas (limpeza), estatística descritiva por segmento e nível, Shapiro-Wilk, qui-quadrado, correlação de Pearson, histograma, série temporal de contratações, insights em texto |
| Automação Industrial | Integração entre sistemas por HTTP/REST (seção 5) |
| Computação em Nuvem | Vercel + Render + Neon (seção 6) |
| Relações Humanas e Cidadania | Dados fictícios, controle de acesso e LGPD (seção 7) |

### Entregas de Ciência de Dados pedidas no FR-97 (pág. 11 e 12)

O sistema separa três coisas: os **cálculos** (feitos no Python), os **gráficos** que os representam e os **insights** em texto que explicam o que eles significam.

| Exigência | Como está no sistema |
|---|---|
| Faturamento descrito por média, mediana e desvio padrão | Indicadores do painel e tabela por segmento e nível; também quartis, amplitude, IQR e coeficiente de variação (`analise.py`) |
| Gráfico de **linha** (evolução de contratações) | "Evolução das contratações", por mês |
| Gráfico de **dispersão** (faturamento × nº de serviços) | "Faturamento × nº de serviços", com a correlação de Pearson |
| **Histograma** (distribuição de faturamento) | "Distribuição do faturamento", faixas pela regra de Sturges |
| **Boxplot** (faturamento por segmento) | "Faturamento por segmento (boxplot)", também por nível, com atípicos pela regra de Tukey. Os números vêm do Python; o desenho é feito em HTML/CSS porque o Chart.js não tem boxplot |
| Pelo menos um teste estatístico interpretado | Três: Shapiro-Wilk (normalidade), qui-quadrado (segmento × nível) e correlação de Pearson |
| Lista de insights estratégicos em texto simples | "O que os dados mostram" (`insights.py`), em ordem de prioridade, mais a comparação entre grupos embaixo do boxplot |

### Decisões técnicas e por que foram tomadas

O plano de ensino sugere alguns caminhos que o projeto seguiu de outro jeito, acompanhando as aulas (em especial "Telas do Backend" e "Ciência de Dados com Python"):

- **Python como serviço (FastAPI) em vez de `ProcessBuilder`.** O Java chama `POST /etl` no Python por HTTP, com uma chave combinada (`X-ETL-Key`). Assim os dois podem ficar em servidores diferentes no Render, e o Python funciona como um microsserviço de análise.
- **Quem grava cada tabela.** O Java grava só a tabela `usuario`. As tabelas da planilha (`cliente`, `contrato`, `consultor`, `segmento`, `servico`, `upload_lote`, `estatistica_lote`, `painel_lote`, `alteracao`) são gravadas pelo Python, numa transação só, e lidas pelo Java (`ConsultaCargaService`). Por isso o modelo de domínio do Java é o `Usuario`, e o modelo da carteira está no banco (`schema.sql`) e no Pandas.
- **Validação em três camadas.** O front ajuda o usuário a corrigir, o Java protege a API (alguém poderia chamar a rota direto, sem a tela) e o Python faz a limpeza final antes de calcular.
- **Painel calculado no Python.** O navegador não calcula nenhum número do painel. O Python calcula o painel de todos os filtros (segmento × nível) e grava um JSON por filtro; trocar o filtro só busca outro resultado pronto.

## 4. Testes

| Parte | Comando | Testes |
|---|---|---|
| Front-end | `npm test` (Vitest) | 83 |
| Back-end | `mvn test` (banco H2 temporário) | 26 |
| Python | `python -m unittest -v` | 27 |

Além dos testes automáticos, o fluxo completo foi testado de ponta a ponta com a planilha `teste-clientes.xlsx` (15 linhas com erros de propósito): 5 linhas aprovadas, 10 recusadas com o motivo, gravação no Neon e painel atualizado.

## 5. Automação Industrial: integração TI/TA

O CTI Nexus é um sistema de **dados comerciais**, não de chão de fábrica. Por transparência, registro o que se aplica e o que não se aplica.

**Não se aplica a este projeto:** sensores (indutivo, capacitivo, ultrassônico etc.), atuadores, robôs industriais, CLP e PC industrial, e o envio/recebimento de sinais para CLP. Não há planta industrial nem sinais físicos, e não foi forçada nenhuma implementação que não existe.

**Aplica-se (bloco 3 da ementa, integração com a TI):**

| Tópico | No CTI Nexus |
|---|---|
| Comunicação entre sistemas | Vue, Java e Python trocam dados por HTTPS/REST em JSON, o mesmo princípio da comunicação entre CLP e sistemas de TI |
| Banco de dados | PostgreSQL no Neon, o mesmo usado pelo back-end |
| Coleta de dados para análise | A planilha Excel é a fonte coletada. Ela cumpre o papel que, numa planta, seria dos sensores enviando dados ao CLP |
| Coleta para planejamento | Os insights por segmento, nível e faturamento apoiam o planejamento comercial, como os dados de chão de fábrica apoiam o planejamento da produção |
| Dashboard e monitoramento | Assim que a carga é liberada, o painel é atualizado. Ele monitora a carteira de clientes no lugar das variáveis de um processo |

### HTTP/REST × Modbus × OPC UA

| | HTTP/REST (usado no projeto) | Modbus (TCP ou RTU) | OPC UA |
|---|---|---|---|
| Onde é usado | Sistemas web, APIs, nuvem | Chão de fábrica: CLPs, inversores, medidores | Integração indústria ↔ TI (Indústria 4.0) |
| Modelo | Cliente-servidor: o cliente pede (`GET`, `POST`) e o servidor responde | Mestre-escravo (cliente-servidor no TCP): o mestre lê ou escreve registradores | Cliente-servidor e também publicação/assinatura |
| Formato dos dados | Texto (JSON), com nomes: `{"segmento": "Indústria"}` | Binário, só números em endereços (coils e registradores de 16 bits); o significado fica num mapa à parte | Modelo de informação com nomes, tipos e hierarquia (nós) |
| Segurança | HTTPS (TLS) + autenticação (JWT no projeto) | Nenhuma nativa | Criptografia, certificados e usuários embutidos |
| Tempo real | Não determinístico; bom para segundos | Ciclos curtos e previsíveis (milissegundos) | Bom para monitoramento; o tempo real rígido fica no campo |

**Semelhanças:** os três seguem o modelo de alguém que pede e alguém que responde, têm um formato combinado de mensagem e podem rodar sobre TCP/IP.
**Diferenças:** o Modbus é simples, rápido e sem segurança, feito para o campo. O HTTP/REST é legível e seguro, feito para sistemas e nuvem. O OPC UA fica no meio do caminho e é a ponte mais comum entre os dois mundos.

## 6. Computação em Nuvem

| Camada | Serviço | Modelo |
|---|---|---|
| Apresentação | Vercel (front Vue) | PaaS, com CDN global (edge locations) |
| Aplicação | Render: API Java e serviço Python, em containers separados | PaaS |
| Dados | Neon (PostgreSQL gerenciado), região São Paulo (`sa-east-1`) | PaaS / banco como serviço |
| Desenvolvimento | GitHub (código e deploy automático) | SaaS |

- **Nuvem pública:** os três provedores são externos. Nuvem privada (servidores da própria empresa) e híbrida (parte em cada) seriam alternativas para uma empresa com regras internas de segurança.
- **IaaS** não foi usado: seria alugar a máquina virtual e cuidar do sistema operacional. Com PaaS, só publico a aplicação.
- **Arquitetura em três camadas:** se o front for atualizado, a API e o banco continuam no ar, porque são serviços independentes.
- **Pilares:** excelência operacional (deploy automático a cada push no GitHub); segurança (HTTPS, senhas e chaves só em variáveis de ambiente); confiabilidade (serviços separados); eficiência (CDN da Vercel); custo (só planos gratuitos).
- **Escalabilidade e balanceamento de carga:** conceituais neste projeto. Nos planos pagos do Render e do Neon é possível aumentar a máquina (vertical) ou o número de instâncias (horizontal).
- **Monitoramento:** logs e uso de CPU/memória no Render, deploys na Vercel, conexões e consultas no Neon.
- **Modelo de responsabilidade compartilhada:** o provedor cuida da infraestrutura, da rede e da disponibilidade; eu cuido da aplicação, dos dados e dos usuários.
- **Custo e contratos:** o projeto foi planejado para custo zero. O limite do plano gratuito é que o Render "dorme" após 15 minutos sem uso e leva cerca de 1 minuto para acordar.

Passo a passo da publicação: [DEPLOY.md](DEPLOY.md) e [estudo/deploy-explicado.md](estudo/deploy-explicado.md).

## 7. Ética, privacidade e LGPD

**Dados usados.** As planilhas do projeto (`modelo-clientes.xlsx`, `teste-clientes.xlsx` e a planilha de exemplo das aulas) têm **dados fictícios**, criados para fins didáticos, com erros de propósito para demonstrar a limpeza. Nenhum dado real de cliente da CTI foi usado. Se dados reais forem fornecidos, eles são **confidenciais** e devem ser usados **só para fins acadêmicos** deste projeto, sem divulgação.

**Por que a LGPD importa aqui.** A Lei Geral de Proteção de Dados (Lei 13.709/2018) protege dados de **pessoas físicas**. Na carteira da CTI, a maior parte dos dados é de empresas, mas a planilha também traz nomes de consultores e e-mails de contato, que podem identificar pessoas. Além disso, faturamento e carteira de clientes são **informação comercial sigilosa** da empresa.

**Como o sistema protege os dados:**

| Princípio | O que o CTI Nexus faz |
|---|---|
| Finalidade e necessidade | Guarda só as colunas do dicionário de dados, usadas na análise comercial |
| Segurança | Senhas com BCrypt (o banco nunca guarda a senha); login com token JWT que expira; HTTPS em todos os serviços; conexão com o banco por SSL; senhas e chaves só em variáveis de ambiente, nunca no GitHub |
| Acesso mínimo | Três papéis: o **gestor** só vê relatório e painel; o **analista** envia e corrige a planilha; o **administrador** aprova contas e define papéis. Um cadastro novo fica pendente até o administrador aprovar |
| Responsabilização | Cada carga registra quem enviou e quem liberou; cada correção feita na tela fica registrada (quem, quando, campo, valor antigo e novo) |
| Isolamento | O navegador nunca acessa o banco; só a API e o serviço Python, com chave própria entre eles |
| Transparência | O painel avisa quando a base é pequena e as conclusões têm alcance limitado |

**Melhorias para uso com dados reais:** política de retenção (apagar cargas antigas), exportação e exclusão a pedido do titular, termo de confidencialidade para quem acessa o sistema e mascarar e-mails nas telas de quem não precisa vê-los.

## 8. Limitações da base e do sistema

- **Base pequena.** A planilha de exemplo tem 36 linhas, das quais 32 são clientes válidos. Com poucos dados por segmento, os testes estatísticos têm pouca força, e o próprio sistema avisa isso no painel. No qui-quadrado, todas as 18 casas (6 segmentos × 3 níveis) esperam menos de 5 clientes. Por isso o sistema calcula o p-valor também por um teste de permutação, que não depende dessa regra, e escreve "sem evidência" em vez de "não depende".
- **Sem histórico.** Cada carga substitui a anterior no painel; ainda não há comparação entre cargas ao longo do tempo.
- **Faixa de faturamento.** A planilha traz o valor exato do faturamento, não a faixa. O sistema monta as faixas no histograma.
- **Moda não exibida como indicador.** A contagem por nível e por segmento já mostra a categoria mais frequente.
- **Plano gratuito.** O primeiro acesso depois de um tempo parado é lento (cold start do Render).

## 9. Próximos passos para a CTI

1. Comparar cargas ao longo do tempo (evolução da carteira mês a mês).
2. Metas por consultor e alerta quando um cliente muda de nível.
3. Importar direto do sistema comercial da CTI, sem depender da planilha.
4. Exportar o painel em PDF para reuniões.
