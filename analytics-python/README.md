# CTI Nexus · Ciência de dados (analytics-python)

Serviço em **Python** que faz o "T" final e o "L" do ETL. Ele recebe do back-end Java as linhas da planilha que já passaram por duas validações (no navegador e no Java). Depois limpa os dados com **pandas**, calcula **todo o painel do Dashboard**, escreve as **conclusões em texto** e grava tudo no **PostgreSQL (Neon)**, numa transação só.

| | Endereço |
|---|---|
| Health check (produção) | https://cti-nexus-etl.onrender.com/health |
| Swagger UI (produção) | https://cti-nexus-etl.onrender.com/docs |
| ReDoc (produção) | https://cti-nexus-etl.onrender.com/redoc |
| Local | http://localhost:8000/health · http://localhost:8000/docs · http://localhost:8000/redoc |

> No plano gratuito do Render, o serviço "dorme" depois de 15 minutos sem uso. O primeiro acesso leva cerca de 1 minuto.

---

## Sumário

1. [Stack](#stack)
2. [Papel na arquitetura](#papel-na-arquitetura)
3. [Pipeline de uma carga](#pipeline-de-uma-carga)
4. [API](#api)
5. [Limpeza e padronização](#limpeza-e-padronização)
6. [Análise estatística](#análise-estatística)
7. [Conclusões em texto (insights)](#conclusões-em-texto-insights)
8. [Gravação no banco](#gravação-no-banco)
9. [Estrutura dos arquivos](#estrutura-dos-arquivos)
10. [Configuração e execução](#configuração-e-execução)
11. [Testes](#testes)

---

## Stack

| Pacote | Versão (`requirements.txt`) | Uso no projeto |
|---|---|---|
| **FastAPI** | 0.115 | API HTTP (`api.py`), com documentação automática em `/docs` e `/redoc` |
| **Uvicorn** | 0.34 | Servidor que roda o FastAPI |
| **Pydantic** | (vem com o FastAPI) | Valida o JSON recebido do Java: `Linha`, `Alteracao` e `PedidoEtl` em `api.py` |
| **pandas** | 2.3 | Limpeza (`limpeza.py`), agrupamentos e estatística (`analise.py`, `insights.py`) |
| **NumPy** | (vem com o pandas) | Base numérica do pandas e do SciPy; não é importado diretamente |
| **SciPy** | 1.18 | Testes estatísticos: Shapiro-Wilk, qui-quadrado e correlação de Pearson |
| **psycopg 3** | 3.2 (`psycopg[binary]`) | Conexão e gravação no PostgreSQL |
| **python-dotenv** | 1.1 | Lê o arquivo `.env` (`DATABASE_URL` e `ETL_CHAVE`) |

**Por que não SQLAlchemy?** As gravações são poucas e conhecidas (9 tabelas), então o `banco.py` usa SQL escrito à mão com o **psycopg**. Assim fica fácil ler exatamente o que vai para o banco, e a transação é controlada com um único `with`.

> **Python 3.14:** os pacotes fixados no `requirements.txt` não têm instalador pronto para o 3.14. Use o Python 3.11 a 3.13, ou instale as versões mais novas dos mesmos pacotes num ambiente virtual (os testes passam com pandas 3.1 e psycopg 3.3).

---

## Papel na arquitetura

```mermaid
flowchart LR
    V["Front-end Vue<br/>valida e corrige"] -->|"POST /api/uploads/validadas<br/>(JWT)"| J["Back-end Java<br/>valida de novo"]
    J -->|"POST /etl<br/>(X-ETL-Key)"| P["Python<br/>limpa, calcula e grava"]
    P -->|"INSERT numa transação"| DB[("PostgreSQL<br/>Neon")]
    J -->|"SELECT do painel pronto"| DB
```

- **Só o Java chama o Python.** O navegador nunca fala com este serviço. O pedido traz o cabeçalho `X-ETL-Key` com uma chave combinada (`ETL_CHAVE`), conferida com `secrets.compare_digest`.
- **O Python é quem grava os dados da planilha.** O Java grava só a tabela `usuario` e depois lê as tabelas que o Python gravou.
- **O navegador não calcula nenhum número do painel.** Indicadores, gráficos, testes e conclusões saem prontos daqui. O Vue só desenha com Chart.js.

---

## Pipeline de uma carga

```mermaid
flowchart TD
    A["api.py<br/>POST /etl: confere a chave e o JSON (Pydantic)"] --> M["main.py<br/>processar_carga()"]
    M --> L["limpeza.py<br/>preparar_clientes(): DataFrame limpo e tipado"]
    L --> E["analise.py<br/>estatisticas_por_segmento()"]
    L --> P["analise.py<br/>montar_paineis(): um painel por filtro"]
    P --> I["insights.py<br/>gerar_insights()"]
    E --> B["banco.py<br/>gravar_lote(): transação única"]
    P --> B
    B --> DB[("Neon")]
    B --> R["200 { loteId, clientesGravados, segmentos, paineis }"]
    L -. "valor que não converte" .-> X["Erro: nada é gravado<br/>(o Java devolve 502 ao front)"]
    B -. "erro no banco" .-> X
```

1. O **Java** envia `POST /etl` com as linhas válidas, as contagens da carga, quem enviou e quem liberou, e o registro das correções feitas na tela.
2. O **`api.py`** confere a chave e o formato do JSON (Pydantic). Se a chave estiver errada, responde **401**; se não houver linhas, **400**.
3. O **`main.py`** roda as etapas na ordem: limpeza → estatísticas por segmento → painéis de todos os filtros → gravação.
4. O **`banco.py`** grava tudo **numa transação só**. Se qualquer etapa falhar, nada fica gravado pela metade, e o Java devolve **502** ao front com o motivo.

---

## API

| Método | Rota | Função |
|---|---|---|
| `GET` | `/health` | Verifica se o serviço está no ar: `{"status": "ok"}` |
| `POST` | `/etl` | Recebe uma carga do Java, processa e grava |

### `POST /etl`

**Cabeçalho:** `X-ETL-Key: <ETL_CHAVE>`. Se `ETL_CHAVE` estiver vazia no `.env`, a chave não é exigida (só para estudo local).

**Corpo** (`PedidoEtl`):

| Campo | Tipo | Descrição |
|---|---|---|
| `arquivoNome` | texto | Nome da planilha |
| `recebidas` | número | Linhas da planilha (válidas + com erro) |
| `invalidas` | número | Linhas que ficaram de fora (no front ou no Java) |
| `comAviso` | número | Linhas que tiveram ajuste automático (ex.: `IND.` → `Indústria`) |
| `enviadoPorId`, `aprovadoPorId` | número | Quem conferiu e quem liberou a carga (auditoria) |
| `linhas` | lista de `Linha` | As colunas da planilha em `snake_case`: `codigo_cliente`, `nome_cliente`, `consultor`, `segmento`, `nivel_cliente`, `faturamento_anual`, `servicos_contratados`, `data_contratacao`, `cidade`, `uf`, `email` |
| `alteracoes` | lista de `Alteracao` | Correções feitas à mão na tela Validação: linha, código, campo, valor antigo e novo, quem e quando |

**Respostas:**

| Código | Situação |
|---|---|
| `200` | Carga gravada: `{"loteId": 27, "clientesGravados": 5, "segmentos": 4, "paineis": 11}` |
| `400` | Nenhuma linha enviada |
| `401` | Chave `X-ETL-Key` ausente ou errada |
| `422` | JSON fora do formato (o Pydantic aponta o campo) |
| `500` | Falha na limpeza ou na gravação; a transação é desfeita |

---

## Limpeza e padronização

A padronização acontece em **três camadas**, cada uma com um objetivo:

| Camada | Arquivo | Objetivo |
|---|---|---|
| Navegador | `frontend-vue/src/utils/normalizacao.js` e `validacao.js` | Mostrar ao usuário o que vai mudar e deixar corrigir antes de gravar |
| Java | `backend-java/.../service/Padronizacao.java` e `ClienteValidacaoService.java` | Não confiar no navegador: aplica as mesmas regras de novo |
| **Python** | **`limpeza.py`** | **Última barreira antes do banco:** limpa de novo e converte cada coluna para o tipo certo |

### Regras aplicadas no caminho (antes → depois)

| Dado | Regra | Antes | Depois |
|---|---|---|---|
| Texto (todas as colunas) | Tira espaços das pontas e espaços repetidos | `"  Ana   Souza "` | `"Ana Souza"` |
| Segmento (sinônimos) | Variações viram o nome oficial | `IND.`, `industria`, `INDÚSTRIA` | `Indústria` |
| | | `comercio` · `servicos` · `saude` · `tec.` · `educacao` | `Comércio` · `Serviços` · `Saúde` · `Tecnologia` · `Educação` |
| Consultor (preposições) | Primeira letra maiúscula; `da`, `das`, `de`, `do`, `dos`, `e` ficam minúsculas | `MARIA DA SILVA` | `Maria da Silva` |
| Nome da empresa e cidade | Só corrige o que está todo em maiúsculas ou todo em minúsculas | `METALÚRGICA ALFA` · `Tech CTI Brasil` | `Metalúrgica Alfa` · `Tech CTI Brasil` (sigla preservada) |
| Código do cliente | Maiúsculas | `cti004` | `CTI004` |
| Nível | Maiúscula | `a` | `A` |
| UF | Maiúsculas | `sp` | `SP` |
| E-mail | Minúsculas | `Compras@Empresa.com.BR` | `compras@empresa.com.br` |
| Faturamento (valores) | Texto vira número com 2 casas | `R$ 1.850.000,00` · `1.850.000` | `1850000.00` |
| Serviços | Separa por `;`, tira espaços e itens vazios | `Internet Dedicada ; Backup;` | `["Internet Dedicada", "Backup"]` (cada um vira um contrato) |
| Data (datas) | `dd/mm/aaaa` ou data do Excel → `aaaa-mm-dd` | `15/01/2025` | `2025-01-15` |
| Opcionais vazios | Viram `NULL` no banco | `cidade = ""` | `cidade = NULL` |

### O que o `limpeza.py` faz (`preparar_clientes`)

1. Monta um `DataFrame` com as 11 colunas.
2. Limpa os espaços de todas as colunas de texto (`str.strip()` e `\s+` → um espaço).
3. Código, nível e UF em maiúsculas; e-mail em minúsculas.
4. `faturamento_anual` → número (`pd.to_numeric`, 2 casas). `data_contratacao` → data (`pd.to_datetime`, formato `%Y-%m-%d`).
5. `servicos_contratados` → lista de serviços (coluna `servicos`).
6. `cidade`, `uf` e `email` vazios → `None`.

### Regras de descarte

| Onde | O que é descartado | Exemplo |
|---|---|---|
| Navegador e Java (antes do Python) | **A linha**, com o motivo, sem gravar | Campo obrigatório vazio; segmento fora da lista; nível diferente de A/B/C; faturamento vazio, não numérico ou ≤ 0; data inexistente (31/02); UF sem 2 letras; e-mail inválido; código repetido na planilha |
| Python | **A carga inteira**, se um valor não puder ser convertido | `faturamento_anual = "abc"` → `errors="raise"` interrompe, a transação é desfeita e o Java devolve 502 |

O Python não descarta linhas em silêncio: se algo passou pelas duas validações e mesmo assim está errado, é sinal de defeito, e é melhor recusar a carga do que gravar um número errado.

---

## Análise estatística

`analise.py` calcula **um painel para cada filtro** do Dashboard (todos os segmentos × A/B/C/todos os níveis, só as combinações que têm clientes). Trocar o filtro na tela só busca outro painel já pronto.

| Grupo | O que é calculado | Função |
|---|---|---|
| Indicadores | Quantidade de clientes, faturamento total, média, mediana, desvio padrão, serviços por cliente | `montar_painel` |
| Medidas por grupo | Do faturamento **por segmento**, **por nível** e da carteira toda: quantidade, média, mediana, desvio padrão, **coeficiente de variação**, **mínimo, Q1, Q3, máximo, amplitude e IQR** | `_resumo_por`, `_resumo` |
| Atípicos e boxplot | Clientes fora da curva (nome e valor) pela regra de Tukey, limites e bigodes (menor e maior valor que não é atípico) | `_resumo` |
| Comparação entre grupos | Frases gravadas no painel (o Dashboard não as mostra mais: o boxplot e a tabela já trazem a comparação): maior valor típico, grupo mais e menos previsível (CV), grupos pequenos demais (menos de 5 clientes) e alerta de assimetria (média 20%+ acima da mediana) | `comparar_grupos` |
| Tabela por segmento (banco) | Quantidade, total, média, mediana e desvio padrão, mais a linha "Todos" | `estatisticas_por_segmento` |
| Frequências (dados categóricos) | Clientes por segmento (com %), por nível A/B/C (com %), por consultor (com faturamento somado), serviços mais contratados | `contar`, `_por_consultor` |
| Série temporal | Contratações por mês, do primeiro ao último mês, incluindo meses sem nenhuma (0) | `_contratacoes_por_mes` |
| Distribuição | Histograma do faturamento com faixas de mesmo tamanho; nº de faixas pela regra de Sturges (`⌈log₂ n⌉ + 1`) | `_histograma` |
| Dispersão | Faturamento × nº de serviços de cada cliente, com o segmento | `montar_painel` |
| Quartil nos insights | Quanto os clientes acima do Q3 somam do faturamento total | `insights.py` |
| CV nos insights | Aponta o segmento mais heterogêneo (CV ≥ 50%) | `insights.py` |

**Desvio padrão:** é o **amostral** (`ddof = 1`, padrão do pandas). Com um cliente só, fica vazio no banco (`NULL`) e 0 no painel.

### Testes estatísticos (SciPy)

Os três devolvem o mesmo formato, mostrado na tela por um único componente: **pergunta**, **resposta**, **conclusão em português simples** e **detalhe** com os números. O nível de significância é 5%.

| Teste | Pergunta | Quando roda |
|---|---|---|
| **Shapiro-Wilk** (`stats.shapiro`) | O faturamento segue a curva normal? | 3 ou mais clientes, com valores diferentes |
| **Qui-quadrado** (`stats.chi2_contingency`) | O nível (A/B/C) depende do segmento? | 2+ segmentos e 2+ níveis. Quando alguma casa da tabela espera menos de 5 clientes, a decisão usa o **teste de permutação** (10.000 sorteios, semente fixa), que não depende dessa regra |
| **Correlação de Pearson** (`stats.pearsonr`) | Quem contrata mais serviços fatura mais? | 3 ou mais clientes, com variação nos dois valores |

**Como os resultados são escritos:**
- p-valor acima de 0,05 **não prova** que não existe relação. O texto diz "não foi encontrada evidência estatística suficiente", porque com poucos clientes o teste tem pouca força.
- Correlação mostra **associação, não causa**. A frase avisa que contratar mais serviços não faz, por si só, o faturamento subir (pode ser que empresas maiores precisem de mais serviços).
- **Teste de permutação** (`_p_valor_por_permutacao`): embaralha os níveis entre os clientes 10.000 vezes e conta em quantos sorteios o χ² fica tão grande quanto o real. Essa proporção é o p-valor. Com base grande, ele coincide com o do SciPy (ex.: 0,0708 × 0,0673 com 600 clientes). O teste exato de Fisher só existe para tabelas 2 × 2 no SciPy, por isso a permutação.
- **Meses com zero** no gráfico de contratações são zeros reais: toda linha aceita tem data válida, e linha sem data é recusada nas três validações.

### Medidas de dispersão e posição

| Medida | Fórmula | Leitura |
|---|---|---|
| **Amplitude** | máximo − mínimo | Distância entre o menor e o maior faturamento. Simples, mas um único cliente fora da curva a estica |
| **Coeficiente de variação (CV)** | desvio padrão ÷ média × 100 | Variação em %, comparável entre grupos de tamanhos diferentes. Acima de 50%: clientes muito diferentes entre si |
| **Quartis (Q1, Q2, Q3)** | `Series.quantile(0.25 / 0.5 / 0.75)`, método linear (igual ao `QUARTIL.INC` do Excel) | 25%, 50% e 75% dos clientes faturam até esse valor. Q2 é a mediana |
| **IQR** (intervalo interquartil) | Q3 − Q1 | Faixa dos 50% do meio; não é afetada pelos extremos |
| **Atípicos (outliers)** | abaixo de Q1 − 1,5 × IQR ou acima de Q3 + 1,5 × IQR (regra de Tukey, a mesma do boxplot) | Clientes muito acima ou abaixo do resto; o painel lista o nome e o valor de cada um |

Exemplo (testes `test_quartis_amplitude_e_coeficiente_de_variacao` e `test_atipicos_pela_regra_de_tukey`): faturamentos de R$ 200 mil a R$ 900 mil dão Q1 = 400 mil, Q3 = 550 mil, IQR = 150 mil, amplitude = 700 mil e CV = 42,8%. Os limites ficam em 175 mil e 775 mil, então o cliente de R$ 900 mil é atípico.

**Como aparece no painel:** em cartões (mínimo, Q1, mediana, Q3, máximo, amplitude, IQR e CV), numa lista dos clientes atípicos da carteira, nas colunas CV, Q1, Q3 e Amplitude da tabela e num **boxplot horizontal por segmento ou nível**. No boxplot, o atípico é calculado dentro do próprio grupo; grupos com menos de 5 clientes aparecem só como pontos, porque quartis de tão poucos valores não são confiáveis. Os limites aparecem com o valor exato, e o limite inferior pode ser negativo: nesse caso, nenhum cliente é atípico para baixo (não existe faturamento negativo). Os cartões mostram o valor arredondado e, embaixo, o exato, porque refazer a conta com os valores arredondados dá outro limite (ex.: Q3 = R$ 3.175.000 aparece como "3,2 mi").

**Interpretação em texto** (`leitura_da_distribuicao`): o Python escreve um parágrafo com a faixa dos 50% do meio, o nível de variação pelo CV (até 15% baixa, até 30% moderada, acima elevada), os clientes acima do limite superior e o aviso de que atípico não quer dizer problema.

**Ainda não calculada:** a moda. No faturamento ela não tem sentido (quase nenhum valor se repete); para segmento e nível, a contagem por categoria já mostra a mais frequente.

---

## Conclusões em texto (insights)

`insights.py` transforma os números em frases, cada uma com **título**, **descrição**, **tipo** e **prioridade** (Alta, Média ou Baixa, nessa ordem):

| Conclusão | Exemplo |
|---|---|
| Segmento que lidera a carteira | "Comércio lidera a carteira" |
| Segmento com maior faturamento médio | "Indústria tem o maior faturamento médio" |
| Peso dos clientes nível A no faturamento | Compara a fatia de clientes com a fatia de faturamento |
| Serviço mais contratado | "Backup é o serviço mais contratado" |
| Oportunidade de venda cruzada | Clientes com um serviço só |
| Concentração do faturamento | Quanto os clientes acima do 3º quartil somam do faturamento total |
| Segmento heterogêneo | Coeficiente de variação ≥ 50% |
| Clientes muito acima (ou abaixo) da curva | Nome dos clientes fora dos limites de Tukey, com o limite exato |
| Média puxada por clientes grandes | Média 20% ou mais acima da mediana (assimetria), com o CV da carteira |
| Base pequena | Menos de 30 clientes: "use como indicação, não como regra" (transparência sobre o limite dos dados) |

---

## Gravação no banco

`banco.py` é o único arquivo que acessa o banco. Tudo acontece dentro de `with conectar() as conexao`: se der erro, desfaz tudo (rollback); se der certo, confirma (commit).

| Ordem | Tabela | O que grava |
|---|---|---|
| 1 | `upload_lote` | A carga: arquivo, contagens, quem enviou e quem liberou. Devolve o `loteId` |
| 2 | `consultor`, `segmento`, `servico` | Cada nome uma vez só; reaproveita os que já existem |
| 3 | `cliente` | Código novo é inserido; código existente é **atualizado** (`ON CONFLICT (codigo) DO UPDATE`) |
| 4 | `contrato` | Apaga os contratos antigos dos clientes da carga e grava os novos (um por serviço) |
| 5 | `estatistica_lote` | A tabela de estatísticas por segmento |
| 6 | `painel_lote` | Um JSON por filtro (segmento × nível): é o que o Dashboard lê |
| 7 | `alteracao` | As correções feitas à mão na tela Validação |

As tabelas são criadas pelo back-end (`backend-java/src/main/resources/schema.sql`) quando ele liga.

---

## Estrutura dos arquivos

| Arquivo | Responsabilidade |
|---|---|
| `api.py` | Rotas `GET /health` e `POST /etl`; modelos Pydantic; confere a chave |
| `main.py` | `processar_carga()`: roda as etapas na ordem |
| `limpeza.py` | `preparar_clientes()`: limpeza e tipos com pandas |
| `analise.py` | Estatísticas por segmento, painéis de todos os filtros e testes estatísticos |
| `insights.py` | Conclusões em texto e funções de apoio (`contar`, `percentual`, `moeda_compacta`) |
| `banco.py` | Conexão (`DATABASE_URL`) e gravação numa transação |
| `test_analise.py` | 27 testes dos cálculos (sem banco) |
| `requirements.txt` | Pacotes |
| `.env.example` | Modelo das variáveis de ambiente |

---

## Configuração e execução

**1. Variáveis de ambiente.** Copie `.env.example` para `.env`:

| Variável | Descrição |
|---|---|
| `DATABASE_URL` | Connection string do Neon, do jeito que o site mostra em **Connect** (sem pooling): `postgresql://USUARIO:SENHA@HOST.neon.tech/neondb?sslmode=require` |
| `ETL_CHAVE` | Chave exigida no cabeçalho `X-ETL-Key`. **Igual** à `ETL_CHAVE` do `backend-java/.env` |

O `.env` tem senha: o Git ignora esse arquivo. Em produção (Render), as duas variáveis ficam no painel do serviço.

**2. Instalar e ligar** (na pasta `analytics-python`):

```bash
python -m venv .venv
.venv\Scripts\activate            # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn api:app --port 8000
```

Teste: http://localhost:8000/health → `{"status": "ok"}`. A documentação interativa fica em http://localhost:8000/docs.

> Ligue o Python **antes** de liberar uma planilha. Sem ele, o Java responde **503** ("o serviço Python está desligado").

---

## Testes

```bash
python -m unittest -v
```

São 27 testes, sem banco nem rede. Eles cobrem média, mediana, desvio padrão amostral, quartis, amplitude, coeficiente de variação, clientes atípicos, histograma (Sturges), contratações por mês com meses vazios, filtros (segmento × nível), carteira por consultor, os três testes estatísticos e as conclusões em texto.

**Teste de ponta a ponta:** com os três serviços ligados, entre como analista, envie `frontend-vue/public/teste-clientes.xlsx` (15 linhas: 5 válidas e 10 com erro de propósito) e libere. O resultado esperado é `201`, o lote novo gravado e o Dashboard mostrando os 5 clientes.
