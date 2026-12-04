# CTI Nexus — como continuar em outra máquina

Diário do que foi feito e passo a passo para montar e ligar o sistema em qualquer computador.
Última atualização: **19/11/2026**.

> **Para o Claude Code na outra máquina:** comece pedindo
> *"leia o README.md e o docs/COMO-CONTINUAR.md e vamos continuar o CTI Nexus"*.
> A memória do Claude fica só no computador onde ele rodou. O `CLAUDE.md` (anotações do assistente) não vai mais para o GitHub: se precisar dele em outra máquina, copie o arquivo à mão.

---

## 1. Onde paramos

- O **front-end** (Vue) está pronto: telas de planilha, validação, relatório, painel e usuários.
- O **back-end** (Spring Boot + JWT) está feito e **ligado ao front** no login, no pedido de acesso, na tela Usuários e no "Esqueci minha senha".
- O **banco** é o PostgreSQL no **Neon** e já tem a tabela `usuario`.
- **Planilha no banco (29/10):** ao clicar em **Liberar para o painel**, as linhas aprovadas vão para o Java, que confere de novo e manda para o **Python**, que grava no Neon. O painel lê a última carga do banco.
- **Ainda falta:** publicar (Render e Vercel).

## 2. O que foi feito em 22/10/2026

| Commit | O que entrou |
|---|---|
| `4686077` | Back-end seguindo a Aula 10 (prof. Daniel Vieira): pom.xml, entidade `Usuario`, BCrypt, login com JWT, filtro JWT, `ConfiguracaoSeguranca`, tela Usuários na API, testes automáticos |
| `061ae61` | Front ligado à API: login, pedido de acesso e tela Usuários passam a usar o banco (antes era demonstração no navegador) |
| `b83b619` | `services/` com uma função por rota (`autenticacaoService.js`, `usuariosService.js`) e endereço padrão no `api.js` (a professora apontou que o `api.js` não mostrava a ligação com o back-end) |
| `b373fa4` | "Esqueci minha senha" com senha temporária e troca obrigatória; `api.js` com timeout e tratamento do 401; olho na senha; visual do login (cartão e texto maior) |

### 29/10/2026: aula "Telas do Backend" (planilha → Java → Python → banco)

- **Back-end:** `UploadController`, `UploadService`, `ClienteValidacaoService`, `Padronizacao`, `Colunas`, `PythonEtlService`, `ConsultaCargaService`, `ClienteController`, `SaudeController` e `schema.sql` com as 8 tabelas da aula.
- **Python** (`analytics-python/`): `api.py` (FastAPI, `POST /etl`), `limpeza.py` (Pandas), `analise.py` (estatísticas por segmento) e `banco.py` (grava numa transação só).
- **Front:** `services/uploadService.js`. O botão **Liberar** espera o servidor gravar, e o Dashboard busca a última carga no banco.
- **Neon:** as tabelas antigas de um exercício anterior (cliente, consultor, contrato, servico, insight, telemetria) foram renomeadas para `antigo_*` e **apagadas em 04/12/2026** (tinham 1 linha de teste cada; nenhuma parte do projeto as usava). O banco ficou só com as 10 tabelas do CTI Nexus.
- **Testes:** `mvn test` com 13 testes e `npm test` com 76.

### 09/11/2026: código digitado na correção não pode repetir

- Na tela **Validação**, o código digitado à mão tem que ser **novo**: não pode estar em outra linha da planilha nem no banco (mesmo que seja o mesmo cliente). O aviso aparece enquanto se digita.
- Motivo: com um código que já existe no banco, o Python **substituiria** os dados daquele cliente (`ON CONFLICT ... DO UPDATE`).
- Nova rota `GET /api/clientes/codigos` (permissão `corrigir_dados`). Ao liberar, o Java confere no banco de novo.

### Como funciona o login (para explicar na apresentação)

```
Tela → store (Pinia) → service → api.js (axios) → Spring (controller → service → repository) → Neon
```

- **Cadastro** (`#/cadastro`) vira um **pedido de acesso** pendente; o administrador aprova e escolhe o papel.
- **Senha** é guardada com **BCrypt** (no Neon aparece `$2a$10$...`, nunca a senha).
- **Login** devolve um **token JWT** (o "crachá"), que o `api.js` manda em toda chamada (`Authorization: Bearer`).
- O **JwtFiltroAutenticacao.java** confere o token, e a **ConfiguracaoSeguranca.java** decide quem entra onde: sem token, 401; sem permissão, 403.
- **Esqueci minha senha:**
  1. A pessoa pede no login.
  2. O administrador define uma senha temporária na tela Usuários.
  3. A pessoa entra com ela e é obrigada a criar a própria senha.
  4. Volta ao login e entra com a senha nova.

---

## 3. Montar o projeto em outra máquina

### 3.1 Programas necessários

- **Git** e **VS Code**.
- **Node.js** (versão 20 ou mais nova), para o front.
- **Java 21 (JDK)** e **Maven**, para o back-end. O jeito mais fácil é instalar no VS Code a extensão **"Extension Pack for Java"** (ou "Java Extension Pack JDK"), que já traz os dois.
  - Confira no terminal: `java -version` tem que mostrar **21**. O Java 8 não serve.

### 3.2 Baixar o projeto

```powershell
git clone https://github.com/simonequeiroz/cti_nexus.git
cd cti_nexus
```

### 3.3 Front-end

```powershell
cd frontend-vue
npm install
```

O arquivo `frontend-vue/.env` é opcional: sem ele, o front usa `http://localhost:8080/api`.

### 3.4 Python

```powershell
cd analytics-python
python -m pip install -r requirements.txt
```

Crie o `analytics-python/.env` copiando o `.env.example`:
- `DATABASE_URL`: a Connection string do Neon, do jeito que o site mostra.
- `ETL_CHAVE`: um texto longo qualquer, **igual** ao `ETL_CHAVE` do `backend-java/.env`.

### 3.5 Back-end: criar o arquivo `backend-java/.env`

Esse arquivo **não vai para o GitHub** (tem a senha do banco), então precisa ser criado em cada máquina:

1. Copie `backend-java/.env.example` para `backend-java/.env`.
2. **Dados do banco:** no site do Neon, entre no projeto **cti_nexus** em uso.
   - São dois projetos com o mesmo nome. O certo é o do endereço que começa com **`ep-late-block-b64cp83y`**.
   - Clique em **Connect**, desligue o **Connection pooling** e copie a Connection string.
3. Preencha as três linhas a partir dessa string: `postgresql://USUARIO:SENHA@HOST/neondb?...`

   ```
   DB_URL=jdbc:postgresql://HOST/neondb?sslmode=require
   DB_USUARIO=USUARIO
   DB_SENHA=SENHA
   ```

   Repare no `jdbc:` na frente e no final só com `?sslmode=require`.
4. **Chave do JWT:** gere uma no PowerShell (slide 26) e cole em `JWT_SECRET_BASE64=`:

   ```powershell
   $bytes = New-Object byte[] 32
   [System.Security.Cryptography.RandomNumberGenerator]::Fill($bytes)
   [Convert]::ToBase64String($bytes)
   ```

   Cada máquina pode ter uma chave diferente. Trocar a chave só faz quem estava logado precisar entrar de novo.

---

## 4. Ligar o sistema

Use **três terminais** no VS Code, nesta ordem:

```powershell
# Terminal 1 — Python (porta 8000): grava a planilha no banco
cd analytics-python
python -m uvicorn api:app --port 8000
```

Teste: http://localhost:8000/health tem que responder `{"status":"ok"}`. Se o Python estiver desligado, liberar a planilha mostra "O serviço de análise está desligado".

```powershell
# Terminal 2 — back-end (porta 8080)
cd backend-java
mvn spring-boot:run
```

O back-end está no ar quando aparece **`Started CtiNexusApplication`**.

```powershell
# Terminal 3 — front-end (porta 5173)
cd frontend-vue
npm run dev
```

Abra **http://localhost:5173/#/login**.

### Usuários de demonstração (senha `123456`)

| Botão "Usar acesso de demonstração" | E-mail |
|---|---|
| Administrador | admin@ctinexus.com |
| Analista de Operações | analista@ctinexus.com |
| Gestor | gestor@ctinexus.com |

Se um botão de demonstração der "senha incorreta", é porque a senha daquele usuário foi trocada num teste. Para voltar:
1. Entre como administrador e abra **Usuários → Editar**.
2. Coloque `123456` de novo.
3. No próximo acesso ele vai pedir para criar uma senha nova (regra da senha temporária).

### Ver o banco no DBeaver

1. Crie uma conexão nova: **Nova conexão → PostgreSQL**.
2. Na aba **Main**, preencha:
   - **Host:** `ep-late-block-b64cp83y.c-2.sa-east-1.aws.neon.tech`
   - **Port:** `5432`
   - **Database:** `neondb`
   - **Username:** `neondb_owner`
   - **Password:** a mesma do `DB_SENHA` do `.env`
3. Na aba **SSL**, marque **Use SSL** e escolha **SSL mode = require**.
4. Clique em **Testar conexão**. Se o DBeaver pedir, baixe o driver.

A tabela fica em **neondb → Schemas → public → Tables → usuario**. Use o DBeaver só para consultar: alterações de usuário devem ser feitas pela tela Usuários, que segue as regras (BCrypt, administrador sempre ativo).

### Ver os usuários no banco

No Neon (**SQL Editor**) ou no DBeaver (**Editor SQL**), rode:

```sql
SELECT id, nome, email, papel, situacao, deve_trocar_senha, criado_em FROM usuario ORDER BY id;
```

---

## 5. Testes da API para a apresentação (sem Thunder Client)

O Thunder Client novo pede login com conta da empresa dele. Em vez disso, use a extensão **REST Client** (humao.rest-client):
1. Abra **`backend-java/testes-api.http`**.
2. Com o back-end ligado, clique em **Send Request** em cada teste, na ordem.

São os testes dos slides 27 a 30 (cadastro, login, rota privada sem e com token, `/me`), a aprovação pelo administrador e o 403 de autorização. Os testes 8 a 12 são da aula "Telas do Backend": `/health`, envio da planilha (uma linha é recusada de propósito), painel e histórico de cargas. Os testes 13 a 16 são da aula "Validação de dados no Backend" (slides 26 e 27, código repetido e data que não existe): só precisam do back-end ligado e do token do teste 9. O token é guardado sozinho entre os testes. Para repetir, troque `@emailTeste` por um e-mail novo, porque o mesmo e-mail não cadastra duas vezes.

Atenção: no VS Code também há a extensão **Supabase**, com um raio verde, que não é usada no projeto. Pode desativar.

## 6. Testes automáticos

```powershell
cd backend-java ; mvn test      # 25 testes do back-end (banco H2 temporário; não precisa do Neon nem do Python)
cd frontend-vue ; npm test      # 84 testes do front (usa services/apiFalsa.js, não precisa do back-end)
```

---

## 7. Cuidados

- **Nunca** mande os arquivos `.env` para o GitHub (o `.gitignore` já bloqueia). Não cole a senha do Neon em chat.
- **Envio para o GitHub:** pelo VS Code, no ícone das três bolinhas → **Sincronizar Alterações**.
- **Arquivos Java com o aviso "non-project file" no VS Code:** use **Ctrl+Shift+P → "Java: Clean Java Language Server Workspace"**.
- **Porta 8080 ocupada:** já tem um back-end ligado. Feche o outro terminal ou o VS Code.

---

## 8. Próximos passos

1. ~~Planilha no back-end~~ ✅ (29/10). ~~Validação com DTO, `@Valid` e `POST /api/clientes/validar`~~ ✅ (05/11).
2. Gráficos analíticos em Python (Matplotlib, `graficos.py`): removidos a pedido da professora (19/11); os gráficos ficam no Dashboard, em Chart.js. ~~Painel calculado no Python~~ ✅ (19/11: `analise.py` + `insights.py` → `painel_lote` → `GET /api/dashboard`). ~~Teste estatístico~~ ✅ (26/11: Shapiro-Wilk no `analise.py`, função `teste_normalidade`; aparece embaixo de "Estatísticas do faturamento" no Dashboard). ~~Qui-quadrado e correlação~~ ✅ (26/11: `teste_qui_quadrado` segmento × nível, embaixo de "Clientes por nível"; `correlacao_servicos_faturamento`, Pearson, embaixo do gráfico de dispersão).
3. **Publicar:** back-end e Python no **Render**, front na **Vercel**. Passo a passo em `docs/DEPLOY.md` (Dockerfile e porta já preparados em 26/11).
   - No Render, defina as mesmas variáveis do `.env`, mais `ADMIN_SENHA` forte e `CORS_ORIGENS` com o endereço da Vercel.
   - O Python também vai para o Render, como outro serviço. O `ETL_URL` do back-end passa a ser o endereço dele + `/etl`.
   - Na Vercel, defina `VITE_API_URL` com o endereço do Render + `/api`.
