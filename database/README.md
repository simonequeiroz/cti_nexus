# Banco de dados: PostgreSQL (Neon)

O CTI Nexus guarda os usuários, as cargas liberadas e o painel já calculado num PostgreSQL hospedado no **Neon**. Funciona com qualquer PostgreSQL (Neon, Azure ou local): o código é o mesmo, só muda o `.env`.

## O que fica guardado

| Tabela | O que guarda | Quem grava |
|---|---|---|
| `usuario` | login, senha criptografada (BCrypt), papel (administrador, analista, gestor) e situação | Java (Spring Boot) |
| `upload_lote` | uma linha por planilha **liberada**: arquivo, contagens, quem enviou, quem liberou e quando | Python |
| `consultor`, `segmento`, `servico` | listas sem repetição (cada nome uma vez só) | Python |
| `cliente` | clientes **válidos**: código, nome, nível, faturamento, data de contratação, cidade, UF, e-mail | Python |
| `contrato` | quais serviços cada cliente contratou | Python |
| `estatistica_lote` | estatísticas de cada carga: uma linha por segmento e uma "Todos" (quantidade, total, média, mediana, desvio) | Python |
| `painel_lote` | o Dashboard inteiro já calculado (JSON), uma linha por filtro (segmento × nível) | Python |
| `alteracao` | correções feitas à mão na tela Validação: quem, o quê, valor antigo e novo | Python |

Linhas com erro **não** são gravadas. O Java só **lê** as tabelas da planilha, para o Dashboard e o Histórico. O Python grava tudo numa transação só: se algo falhar, nada fica pela metade.

O cliente é único pelo **código**. Se o mesmo código vier numa carga nova, os dados dele são atualizados, sem duplicar. O Dashboard mostra sempre a carga mais recente.

## Criar as tabelas

Não precisa fazer nada: o back-end cria as tabelas sozinho quando liga (`spring.sql.init.mode=always`, com `CREATE TABLE IF NOT EXISTS`, que nunca apaga dados).

O schema oficial fica em **[`backend-java/src/main/resources/schema.sql`](../backend-java/src/main/resources/schema.sql)**. O [`schema.sql`](schema.sql) desta pasta só aponta para ele, para existir um lugar só onde mudar o banco. Para olhar ou rodar no DBeaver, abra o arquivo do back-end.

## Conferir depois de liberar `dados.xlsx`

Rode no DBeaver ou no **SQL Editor** do Neon. Mais consultas, comentadas uma a uma (cargas, clientes, contratos, o JSON do painel, as conclusões e quem corrigiu o quê), estão em [`consultas-neon.sql`](consultas-neon.sql).

```sql
SELECT total_linhas, linhas_validas, linhas_invalidas
  FROM upload_lote ORDER BY id DESC LIMIT 1;                    -- 36, 32, 4

SELECT COUNT(*) FROM cliente;     -- 32
SELECT COUNT(*) FROM segmento;    -- 6
SELECT COUNT(*) FROM consultor;   -- 4
SELECT COUNT(*) FROM servico;     -- 6
SELECT COUNT(*) FROM contrato;    -- 61

-- Carteira inteira da última carga: 32 clientes, média 2261250.00, mediana 1470000.00
SELECT quantidade, faturamento_total, faturamento_medio, faturamento_mediana
  FROM estatistica_lote
 WHERE lote_id = (SELECT MAX(id) FROM upload_lote) AND segmento = 'Todos';

-- O mesmo número dentro do JSON do painel (filtro "todos": segmento e nível vazios)
SELECT dados::json -> 'indicadores' ->> 'faturamentoMedio'
  FROM painel_lote
 WHERE lote_id = (SELECT MAX(id) FROM upload_lote) AND segmento = '' AND nivel = '';   -- 2261250.0

-- Clientes por segmento: Comércio 8, Indústria 7, Serviços 7, Saúde 4, Educação 3, Tecnologia 3
SELECT s.nome AS segmento, COUNT(*) AS clientes
  FROM cliente c JOIN segmento s ON s.id = c.segmento_id
 GROUP BY s.nome ORDER BY clientes DESC;

-- Lista dos clientes
SELECT c.codigo, c.nome, s.nome AS segmento, c.nivel, c.faturamento_anual
  FROM cliente c JOIN segmento s ON s.id = c.segmento_id
 ORDER BY c.nome;
```

## Configurar a conexão (Neon)

No Neon, em **Connect**, copie a connection string **sem pooling**. Ela tem este formato:
`postgresql://USUARIO:SENHA@HOST.neon.tech/neondb?sslmode=require&channel_binding=require`

| Onde | Variáveis |
|---|---|
| `backend-java/.env` | `DB_URL=jdbc:postgresql://HOST.neon.tech/neondb?sslmode=require` (sem usuário, senha e `channel_binding`), `DB_USUARIO`, `DB_SENHA` |
| `analytics-python/.env` | `DATABASE_URL=postgresql://USUARIO:SENHA@HOST.neon.tech/neondb?sslmode=require` |

- No site publicado, as mesmas variáveis ficam no **Environment** de cada serviço do Render (veja [docs/DEPLOY.md](../docs/DEPLOY.md)).
- O Neon "dorme" quando fica parado: o primeiro pedido pode demorar alguns segundos. Não precisa de firewall.
- **Nunca** coloque o link no Git nem em conversa: ele tem a senha. Os arquivos `.env` estão no `.gitignore`.
- No **Azure**: crie o banco no PostgreSQL Servidor Flexível e libere no firewall o seu IP e o dos serviços publicados.
