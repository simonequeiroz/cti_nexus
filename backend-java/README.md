# CTI Nexus · Back-end (backend-java)

API REST em **Java 21 + Spring Boot**. É a camada de **segurança e regras de negócio**: autentica e autoriza cada pedido, **valida de novo** as linhas da planilha que chegam do navegador e **encaminha** as válidas ao serviço Python, que grava os dados analíticos. Também entrega ao front o painel que o Python já calculou.

| | Endereço |
|---|---|
| API em produção (Render) | https://cti-nexus-api.onrender.com/api |
| Health check (produção) | https://cti-nexus-api.onrender.com/api/health → `{"status":"ok"}` |
| Local | http://localhost:8080/api/health |

> No plano gratuito do Render, a API "dorme" depois de 15 minutos sem uso. O primeiro pedido leva de 1 a 2 minutos.

---

## Sumário

1. [Stack](#stack)
2. [Responsabilidades e regra de ouro](#responsabilidades-e-regra-de-ouro)
3. [Arquitetura em camadas](#arquitetura-em-camadas)
4. [O caminho de um envio de planilha](#o-caminho-de-um-envio-de-planilha)
5. [Segurança: JWT e permissões](#segurança-jwt-e-permissões)
6. [Validação no servidor](#validação-no-servidor)
7. [Tratamento centralizado de erros](#tratamento-centralizado-de-erros)
8. [Endpoints](#endpoints)
9. [Mapa de classes](#mapa-de-classes)
10. [Configuração e execução](#configuração-e-execução)
11. [Testes](#testes)

---

## Stack

| Tecnologia | Versão | Uso no projeto |
|---|---|---|
| **Java** | 21 | Linguagem (records, `switch` moderno, `HttpClient`) |
| **Spring Boot** | 4.1.1 | Configuração automática, servidor embutido e injeção de dependências |
| **Spring Web MVC** | (Boot) | Controllers REST (`@RestController`) e chamada HTTP ao Python (`RestClient`) |
| **Spring Security** | (Boot) | Filtro JWT, permissões por rota, BCrypt e CORS |
| **Spring Data JPA / Hibernate** | (Boot) | Entidade `Usuario` e `UsuarioRepository`; `JdbcTemplate` para ler as tabelas do Python |
| **Bean Validation** (Jakarta Validation) | (Boot) | `@NotBlank`, `@Pattern`, `@Positive`... nos DTOs, ativados com `@Valid` |
| **JJWT** | 0.12.6 | Cria e confere o token JWT (HS256) |
| **PostgreSQL JDBC** | (Boot) | Driver do banco Neon |
| **H2** | (Boot, só testes) | Banco em memória para `mvn test`, sem Neon nem Python |
| **Maven** | 3.9 | Build e dependências (`pom.xml`) |

> A atividade cita o Spring Boot 3.5. Este projeto foi criado pelo Spring Initializr com o **4.1.1**. A diferença visível é o nome do starter web: `spring-boot-starter-webmvc` no 4.x, em vez de `spring-boot-starter-web` no 3.x. O código das aulas funciona igual.

---

## Responsabilidades e regra de ouro

| # | Responsabilidade | Classes principais | Grava no banco? |
|---|---|---|---|
| 1 | **Autenticação e autorização:** login, pedido de acesso, senha temporária, papéis e permissões | `AutenticacaoController`, `AutenticacaoService`, `JwtService`, `JwtFiltroAutenticacao`, `ConfiguracaoSeguranca` | **Sim, só a tabela `usuario`** |
| 2 | **Validação no servidor:** confere de novo cada linha da planilha | `UploadService`, `ClienteValidacaoService`, `Padronizacao` | Não |
| 3 | **Chamada ao Python:** envia as linhas válidas para `POST /etl` | `PythonEtlService` | Não: **quem grava os dados analíticos é o Python** |
| 4 | **Leitura do painel:** entrega o painel que o Python calculou | `DashboardController`, `ConsultaCargaService` | Não (só `SELECT`) |

### Regra de ouro: *never trust the client*

Tudo o que roda no navegador pode ser alterado: com o DevTools, com o Thunder Client ou chamando a API direto. Por isso:

- O front valida para **ajudar o usuário** a corrigir. O back-end valida de novo para **proteger os dados**. Uma linha com erro **nunca** chega ao Python.
- A permissão de cada tela é conferida **no servidor**, rota por rota, pelo papel que está dentro do token assinado. Esconder um botão no front não protege nada.
- Quem enviou e quem liberou a carga vem do **token**, não de um campo do JSON.

---

## Arquitetura em camadas

Cada pacote tem uma responsabilidade, e uma camada só chama a de baixo:

```text
backend-java/
├── Dockerfile                        # imagem usada no Render (build Maven + JRE 21)
├── pom.xml                           # dependências
├── .env.example                      # modelo das variáveis de ambiente
├── testes-api.http                   # roteiro de chamadas (extensão REST Client)
└── src/main/
    ├── resources/
    │   ├── application.properties    # porta, banco, JWT, CORS, upload e endereço do Python
    │   └── schema.sql                # cria as tabelas ao ligar (CREATE TABLE IF NOT EXISTS)
    └── java/br/com/ctinexus/
        ├── CtiNexusApplication.java  # main: liga o servidor
        ├── controller/               # porta de entrada HTTP: recebe, chama o service, devolve
        ├── service/                  # regras de negócio: valida, orquestra, chama o Python
        ├── repository/               # acesso ao banco com Spring Data JPA
        ├── model/                    # entidade Usuario e os enums Papel e SituacaoUsuario
        ├── dto/                      # formatos do JSON que entra e sai (records)
        ├── security/                 # JwtService e o filtro que confere o token
        └── config/                   # segurança, tratamento de erros e dados iniciais
```

```mermaid
flowchart LR
    F["Front-end Vue<br/>(axios + JWT)"] -->|"HTTP + JSON"| FI["JwtFiltroAutenticacao<br/>confere o token"]
    FI --> C["controller/"]
    C --> S["service/"]
    S --> R["repository/<br/>UsuarioRepository"]
    R --> DB[("PostgreSQL<br/>Neon")]
    S -->|"JdbcTemplate (SELECT)"| DB
    S -->|"POST /etl + X-ETL-Key"| P["Python<br/>FastAPI"]
    P -->|"grava os dados analíticos"| DB
    C -. "exceções" .-> E["TratadorDeErros<br/>(@RestControllerAdvice)"]
```

### Princípios aplicados

- **Injeção de dependência pelo construtor:** cada classe recebe o que usa no construtor, guarda em campos `final` e não usa `@Autowired`. Assim fica claro do que a classe depende, e nos testes dá para montar a classe à mão.
- **DTOs com `record`:** os formatos de entrada e saída são imutáveis (`LoginRequest`, `ClienteDTO`, `ErroResponse`...). A entidade `Usuario` nunca sai pela API: sai o `UsuarioResponse`, **sem a senha**.
- **Controller fino:** o controller só recebe, chama o service e devolve. A regra fica no service.
- **Tratamento centralizado de erros:** os services lançam `RegraDeNegocioException(status, mensagem)`. O `TratadorDeErros` transforma qualquer erro em `{status, mensagem, campos}`.
- **Uma tabela para o Java:** o Java grava só `usuario`. As tabelas da planilha são do Python, e o Java só as lê (`ConsultaCargaService`, com `JdbcTemplate`).

---

## O caminho de um envio de planilha

```mermaid
sequenceDiagram
    participant F as Front (Vue)
    participant C as UploadController
    participant U as UploadService
    participant V as ClienteValidacaoService
    participant P as PythonEtlService
    participant Py as Python /etl
    F->>C: POST /api/uploads/validadas (Bearer token)
    C->>U: liberar(pedido, usuário do token)
    U->>U: confere limite de linhas
    U->>V: validar(linhas)
    V-->>U: erros e ajustes de cada linha
    U->>P: enviar(somente as válidas + alterações)
    P->>Py: POST /etl (X-ETL-Key)
    Py-->>P: 200 {loteId, clientesGravados}
    U-->>F: 201 {loteId, linhasValidas, rejeitadas}
```

| Código | Quando acontece |
|---|---|
| `201` | Linhas válidas gravadas pelo Python |
| `400` | Pedido malformado ou sem linhas |
| `401` | Sem token, ou token vencido ou adulterado |
| `403` | O papel não tem a permissão (ex.: gestor tentando liberar) |
| `422` | Nenhuma linha válida, ou acima de `UPLOAD_MAX_LINHAS` |
| `502` | O Python respondeu com erro (ex.: chave errada) |
| `503` | O Python está desligado ou não respondeu |

---

## Segurança: JWT e permissões

1. `POST /api/auth/login` confere a senha com **BCrypt** e a situação da conta. Só `ATIVO` entra; `PENDENTE` e `DESATIVADO`, não.
2. O `JwtService` gera o token **HS256**, assinado com `JWT_SECRET_BASE64`. O token leva o e-mail (`sub`), o `id` e o `papel`, e vale 120 minutos.
3. Em todo pedido, o `JwtFiltroAutenticacao` lê `Authorization: Bearer <token>`, confere a assinatura e a validade e carrega as **permissões do papel**.
4. O `ConfiguracaoSeguranca` decide quem entra em cada rota. A API é **STATELESS** (sem sessão no servidor), com CSRF desligado (o token vai no cabeçalho, não em cookie) e CORS liberado só para `CORS_ORIGENS`.

| Papel | Permissões (`model/Papel.java`) |
|---|---|
| `ADMINISTRADOR` | Todas, inclusive `gerenciar_usuarios` |
| `ANALISTA` | `enviar_planilha`, `corrigir_dados`, `aprovar_carga`, `ver_relatorio`, `ver_painel` |
| `GESTOR` | `ver_relatorio`, `ver_painel` |

Na primeira vez que liga, o `DadosIniciais` cria o administrador (`ADMIN_EMAIL` / `ADMIN_SENHA`) e, se `DEMO_USUARIOS=true`, o analista e o gestor de demonstração.

---

## Validação no servidor

Duas camadas, como nas aulas "Validação de dados no Backend" e "Telas do Backend":

| Camada | Onde | O que confere |
|---|---|---|
| **DTO + Bean Validation** | `dto/ClienteDTO.java` + `@Valid` em `POST /api/clientes/validar` | Regras de **um campo**: `@NotBlank`, `@Size`, `@Pattern` (nível A/B/C, UF com 2 letras, e-mail), `@Positive` (faturamento), `@NotNull` (data) |
| **Service** | `service/ClienteValidacaoService.java` (chamado pelo `UploadService`) | Regras que dependem de **lógica ou do lote**: padroniza cada campo (`Padronizacao`), segmento da lista, data que existe no calendário, código **repetido na planilha** e código digitado na correção que **já existe no banco** |

Cada linha volta com a lista de **erros** (bloqueiam a linha) e de **ajustes** (ex.: `"IND." virou "Indústria"`), que contam como "linhas com ajuste" na carga.

---

## Tratamento centralizado de erros

`config/TratadorDeErros.java` (`@RestControllerAdvice`) transforma qualquer erro no mesmo formato (`dto/ErroResponse`):

```json
{ "status": 400, "mensagem": "Confira os campos destacados.", "campos": { "faturamentoAnual": "O faturamento anual deve ser maior que zero" } }
```

| Exceção | Status | Origem |
|---|---|---|
| `RegraDeNegocioException` | O que o service escolher (401, 403, 404, 409, 422, 502, 503) | Regras de negócio e falhas na chamada ao Python |
| `MethodArgumentNotValidException` / `HandlerMethodValidationException` | 400 + `campos` | `@Valid` no DTO |
| `HttpMessageNotReadableException` | 400 | JSON malformado ou data/número que não converte |

Os erros de segurança (401 sem token, 403 sem permissão) também saem em JSON, pelo `ConfiguracaoSeguranca`.

---

## Endpoints

Base: `/api`. As rotas marcadas como **logado** exigem `Authorization: Bearer <token>`.

| Método | Rota | Acesso | Função |
|---|---|---|---|
| `GET` | `/api/health` | público | `{"status":"ok"}` |
| `POST` | `/api/auth/login` | público | `{email, senha}` → `{token, tipo, usuario}` |
| `POST` | `/api/auth/cadastro` | público | Pedido de acesso; fica `PENDENTE` |
| `POST` | `/api/auth/esqueci-senha` | público | Avisa o administrador (resposta sempre igual, para não revelar e-mails) |
| `POST` | `/api/auth/trocar-senha` | logado | Troca a própria senha (obrigatório após senha temporária) |
| `GET` | `/api/auth/me` | logado | Dados de quem está logado |
| `GET` | `/api/privado` | logado | Rota de teste da aula de JWT |
| `POST` | `/api/uploads/validadas` | `aprovar_carga` | Valida de novo e encaminha ao Python |
| `GET` | `/api/uploads` | `ver_painel` | Cargas gravadas (quem enviou, quem liberou, contagens) |
| `GET` | `/api/dashboard?segmento=&nivel=` | `ver_painel` | Painel já calculado pelo Python para o filtro |
| `GET` | `/api/clientes` | `ver_painel` | Clientes da última carga |
| `GET` | `/api/clientes/codigos` | `corrigir_dados` | Códigos já cadastrados (a correção não pode repetir) |
| `POST` | `/api/clientes/validar` | `enviar_planilha` | DTO + `@Valid`, sem gravar (aula de validação) |
| `GET` · `POST` | `/api/admin/usuarios` | `gerenciar_usuarios` | Lista ou cadastra usuários |
| `PUT` | `/api/admin/usuarios/{id}` | `gerenciar_usuarios` | Edita nome, e-mail, papel e senha |
| `PATCH` | `/api/admin/usuarios/{id}/status` | `gerenciar_usuarios` | Aprova pedido, desativa ou reativa |
| `PATCH` | `/api/admin/usuarios/{id}/senha` | `gerenciar_usuarios` | Define senha temporária |
| `DELETE` | `/api/admin/usuarios/{id}` | `gerenciar_usuarios` | Recusa um pedido de acesso |

O arquivo `testes-api.http` tem um roteiro pronto para testar todas elas (extensão REST Client do VS Code).

---

## Mapa de classes

**Inicialização e configuração**

| Classe | Papel |
|---|---|
| `CtiNexusApplication` | `main`: liga o Spring Boot |
| `config/ConfiguracaoSeguranca` | Regras por rota, STATELESS, CORS, BCrypt e filtro JWT |
| `config/TratadorDeErros` | Erros em JSON (`@RestControllerAdvice`) |
| `config/DadosIniciais` | Cria o administrador e os usuários de demonstração (`CommandLineRunner`) |

**Autenticação e usuários**

| Classe | Papel |
|---|---|
| `controller/AutenticacaoController` + `service/AutenticacaoService` | Login, pedido de acesso, esqueci a senha, troca de senha, `/me` |
| `controller/AdminUsuarioController` + `service/UsuarioService` | Gestão de contas pelo administrador |
| `security/JwtService` | Gera e confere o token |
| `security/JwtFiltroAutenticacao` | Lê o `Bearer` de cada pedido e carrega as permissões |
| `model/Usuario` (`@Entity`) · `model/Papel` · `model/SituacaoUsuario` | Tabela `usuario`, papéis com permissões e situação (`PENDENTE`, `ATIVO`, `DESATIVADO`) |
| `repository/UsuarioRepository` | `JpaRepository<Usuario, Long>` |
| `dto/LoginRequest`, `LoginResponse`, `CadastroRequest`, `TrocarSenhaRequest`, `EsqueciSenhaRequest`, `SenhaTemporariaRequest`, `UsuarioAdminRequest`, `AlterarSituacaoRequest`, `UsuarioResponse` | Formatos de entrada e saída |

**Planilha e painel**

| Classe | Papel |
|---|---|
| `controller/UploadController` + `service/UploadService` | Recebe as linhas, valida de novo, envia ao Python, lista as cargas |
| `service/ClienteValidacaoService` | Valida cada linha (mesmas regras do front) |
| `service/Padronizacao` · `service/Colunas` | Regras de padronização e nomes das colunas |
| `service/PythonEtlService` | `POST /etl` com `X-ETL-Key`; conexão de 5 s e leitura de até 5 min |
| `controller/ClienteValidacaoController` | `POST /api/clientes/validar` com `@Valid` |
| `controller/ClienteController` | Clientes da última carga e códigos cadastrados |
| `controller/DashboardController` + `service/ConsultaCargaService` | Lê `painel_lote`, `upload_lote` e `cliente` com `JdbcTemplate` |
| `controller/SaudeController` · `controller/PrivadoController` | Health check e rota de teste do JWT |
| `service/RegraDeNegocioException` | Erro de negócio com status HTTP |
| `dto/ClienteDTO`, `UploadDtos`, `LinhaPlanilha`, `PainelResponse`, `ErroResponse` | Formatos da planilha, do painel e dos erros |

---

## Configuração e execução

**Pré-requisitos:** Java 21 (JDK) e Maven 3.9+. O Spring Boot não se instala à parte: o Maven baixa tudo pelo `pom.xml`.

**1. Variáveis de ambiente.** Copie `.env.example` para `.env` (o Spring lê esse arquivo sozinho, por `spring.config.import`):

| Variável | Descrição |
|---|---|
| `DB_URL` | `jdbc:postgresql://HOST.neon.tech/neondb?sslmode=require`. Não cole o link inteiro do Neon: separe usuário e senha e tire o `channel_binding` |
| `DB_USUARIO`, `DB_SENHA` | Credenciais do banco |
| `JWT_SECRET_BASE64` | 32 bytes aleatórios em Base64. Sem ela, o sistema não sobe |
| `ADMIN_EMAIL`, `ADMIN_SENHA` | Primeiro administrador |
| `DEMO_USUARIOS`, `DEMO_SENHA` | Cria (ou não) o analista e o gestor de demonstração |
| `CORS_ORIGENS` | Endereços do front, separados por vírgula, sem `/` no final |
| `ETL_URL` | `http://localhost:8000/etl` (local) ou o endereço do Python no Render + `/etl` |
| `ETL_CHAVE` | **Igual** à `ETL_CHAVE` do `analytics-python/.env` |
| `UPLOAD_MAX_LINHAS` | Máximo de linhas por envio (padrão 20000) |
| `PORT` | Definida pelo Render; no PC, 8080 |

Para gerar a chave do JWT no PowerShell:

```powershell
$b = New-Object byte[] 32; [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($b); [Convert]::ToBase64String($b)
```

**2. Rodar** (na pasta `backend-java`, com o Python já ligado):

```bash
mvn spring-boot:run
curl http://localhost:8080/api/health     # {"status":"ok"}
```

Na primeira vez, o back-end cria as tabelas (`schema.sql`) e os usuários iniciais.

**3. Produção (Render).** O `Dockerfile` compila com Maven e roda o `.jar` num JRE 21. As mesmas variáveis do `.env` ficam no painel do Render. Passo a passo: [docs/DEPLOY.md](../docs/DEPLOY.md).

---

## Testes

```bash
mvn test
```

São 26 testes com banco **H2 em memória**, sem Neon nem Python:

| Classe | O que cobre |
|---|---|
| `AutenticacaoFluxoTest` | Login, pedido de acesso, aprovação, senha temporária e permissões por papel |
| `ClienteValidacaoServiceTest` | Regras de validação e padronização de cada campo |
| `ClienteValidarRotaTest` | `POST /api/clientes/validar` com `@Valid` e as mensagens de erro |
| `UploadFluxoTest` | Envio da planilha: linhas rejeitadas, limite, Python fora do ar e permissões |
| `DashboardRotaTest` | `GET /api/dashboard` com e sem filtro |
