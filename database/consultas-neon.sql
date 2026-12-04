-- =====================================================================
-- consultas-neon.sql — consultas para VER OS DADOS gravados no banco do CTI Nexus.
-- Funciona no Neon (SQL Editor) e no DBeaver (Editor SQL).
-- Como usar: copie UMA consulta por vez, cole no editor e clique em Run/Executar.
-- O "--" começa um comentário: o banco ignora.
-- Números esperados = depois de liberar dados.xlsx (36 linhas, 32 válidas).
-- Tabelas criadas por: backend-java/src/main/resources/schema.sql
-- =====================================================================


-- 1) AS CARGAS: cada planilha LIBERADA vira uma carga (a mais nova é a do Dashboard).
--    Esperado na mais nova: 36 linhas · 32 válidas · 4 inválidas.
SELECT l.id, l.arquivo_nome, l.criado_em,
       l.total_linhas, l.linhas_validas, l.linhas_invalidas, l.linhas_com_ajuste,
       ue.nome AS enviado_por, ua.nome AS liberado_por
  FROM upload_lote l
  LEFT JOIN usuario ue ON ue.id = l.enviado_por
  LEFT JOIN usuario ua ON ua.id = l.aprovado_por
 ORDER BY l.id DESC;


-- 2) QUANTOS REGISTROS TEM EM CADA TABELA (tudo de uma vez).
--    Esperado: cliente 32 · segmento 6 · consultor 4 · servico 6 · contrato 61.
--    estatistica_lote = 7 por carga (6 segmentos + "Todos"); painel_lote = 1 por filtro.
SELECT 'upload_lote' AS tabela, COUNT(*) AS registros FROM upload_lote
UNION ALL SELECT 'cliente',          COUNT(*) FROM cliente
UNION ALL SELECT 'segmento',         COUNT(*) FROM segmento
UNION ALL SELECT 'consultor',        COUNT(*) FROM consultor
UNION ALL SELECT 'servico',          COUNT(*) FROM servico
UNION ALL SELECT 'contrato',         COUNT(*) FROM contrato
UNION ALL SELECT 'estatistica_lote', COUNT(*) FROM estatistica_lote
UNION ALL SELECT 'painel_lote',      COUNT(*) FROM painel_lote
UNION ALL SELECT 'alteracao',        COUNT(*) FROM alteracao
UNION ALL SELECT 'usuario',          COUNT(*) FROM usuario;


-- 3) OS CLIENTES JÁ LIMPOS PELO PYTHON, com o nome do segmento e do consultor.
--    O cliente guarda só o NÚMERO (id) do segmento e do consultor; o JOIN busca o nome.
SELECT c.codigo, c.nome, s.nome AS segmento, co.nome AS consultor,
       c.nivel, c.faturamento_anual, c.data_contratacao, c.cidade, c.uf
  FROM cliente c
  JOIN segmento  s  ON s.id  = c.segmento_id
  JOIN consultor co ON co.id = c.consultor_id
 WHERE c.lote_id = (SELECT MAX(id) FROM upload_lote)   -- só a carga mais nova
 ORDER BY c.nome;


-- 4) QUAIS SERVIÇOS CADA CLIENTE CONTRATOU (tabela contrato).
--    A data de contratação fica no cliente: a planilha tem uma data por cliente.
SELECT c.nome AS cliente, sv.nome AS servico, ct.ordem, c.data_contratacao
  FROM contrato ct
  JOIN cliente c  ON c.id  = ct.cliente_id
  JOIN servico sv ON sv.id = ct.servico_id
 ORDER BY c.nome, ct.ordem;


-- 5) O MESMO NÚMERO DO GRÁFICO "Clientes por segmento", calculado direto no banco.
--    Esperado: Comércio 8 · Indústria 7 · Serviços 7 · Saúde 4 · Educação 3 · Tecnologia 3.
SELECT s.nome AS segmento, COUNT(*) AS clientes, SUM(c.faturamento_anual) AS faturamento
  FROM cliente c
  JOIN segmento s ON s.id = c.segmento_id
 WHERE c.lote_id = (SELECT MAX(id) FROM upload_lote)
 GROUP BY s.nome
 ORDER BY clientes DESC;


-- 6) AS ESTATÍSTICAS DA CARGA MAIS NOVA (tabela estatistica_lote): uma linha por segmento + "Todos".
--    Esperado em "Todos": 32 clientes · total 72360000.00 · média 2261250.00 · mediana 1470000.00.
SELECT segmento, quantidade, faturamento_total, faturamento_medio,
       faturamento_mediana, faturamento_desvio_padrao
  FROM estatistica_lote
 WHERE lote_id = (SELECT MAX(id) FROM upload_lote)
 ORDER BY quantidade DESC;


-- 7) O JSON QUE O DASHBOARD LÊ (tabela painel_lote), no filtro "todos" (segmento e nível vazios).
--    É exatamente isto que o Spring entrega em GET /api/dashboard.
SELECT lote_id, segmento, nivel, dados
  FROM painel_lote
 WHERE lote_id = (SELECT MAX(id) FROM upload_lote) AND segmento = '' AND nivel = '';


-- 8) PEGANDO PEDAÇOS DO JSON: clientes, média, mediana e desvio padrão.
--    "->" entra num campo do JSON; "->>" devolve o valor como texto.
--    Esperado: 32 clientes · média 2261250.0 · mediana 1470000.0.
SELECT lote_id,
       dados::json ->> 'quantidade'                           AS clientes,
       dados::json -> 'indicadores' ->> 'faturamentoMedio'    AS media,
       dados::json -> 'indicadores' ->> 'faturamentoMediana'  AS mediana,
       dados::json -> 'indicadores' ->> 'desvioPadrao'        AS desvio_padrao
  FROM painel_lote
 WHERE segmento = '' AND nivel = ''
 ORDER BY lote_id DESC;


-- 9) AS CONCLUSÕES (insights) QUE APARECEM NO DASHBOARD, da mais para a menos importante.
SELECT i ->> 'prioridade' AS prioridade, i ->> 'tipo' AS tipo,
       i ->> 'titulo' AS titulo, i ->> 'descricao' AS descricao
  FROM painel_lote,
       json_array_elements(dados::json -> 'insights') AS i
 WHERE lote_id = (SELECT MAX(id) FROM upload_lote) AND segmento = '' AND nivel = '';


-- 10) OS FILTROS JÁ CALCULADOS: um painel para cada combinação de segmento e nível ('' = todos).
SELECT segmento, nivel, LENGTH(dados) AS tamanho_do_json
  FROM painel_lote
 WHERE lote_id = (SELECT MAX(id) FROM upload_lote)
 ORDER BY segmento, nivel;


-- 11) QUEM CORRIGIU O QUÊ NA TELA VALIDAÇÃO antes de liberar (trilha de auditoria).
SELECT a.lote_id, a.alterado_em, u.nome AS usuario, a.linha, a.codigo_cliente,
       a.campo, a.valor_antigo, a.valor_novo
  FROM alteracao a
  LEFT JOIN usuario u ON u.id = a.usuario_id
 ORDER BY a.alterado_em DESC;


-- 12) COMPARAR AS CARGAS: os números principais de cada planilha liberada, lado a lado.
--     O Dashboard mostra só a mais nova; as antigas continuam guardadas no painel_lote.
--     Útil quando planilhas diferentes (ou correções diferentes) foram liberadas.
--     A tabela cliente guarda só a versão mais recente de cada cliente; os valores de cada
--     carga ficam no JSON do painel, por isso a comparação lê do painel_lote.
SELECT l.id, l.arquivo_nome, l.criado_em,
       p.dados::json ->> 'quantidade'                         AS clientes,
       p.dados::json -> 'indicadores' ->> 'faturamentoTotal'  AS faturamento_total,
       p.dados::json -> 'indicadores' ->> 'faturamentoMedio'  AS media,
       p.dados::json -> 'indicadores' ->> 'faturamentoMediana' AS mediana
  FROM upload_lote l
  JOIN painel_lote p ON p.lote_id = l.id AND p.segmento = '' AND p.nivel = ''
 ORDER BY l.id;


-- ---------------------------------------------------------------------
-- LIMPAR PARA TESTAR DE NOVO (CUIDADO: apaga os dados enviados e o painel!)
-- O banco é o mesmo do site publicado: o Dashboard no ar fica vazio até liberar a planilha de novo.
-- Ordem: clientes primeiro (os contratos caem junto), depois as cargas (estatísticas, painéis
-- e alterações caem junto), por fim consultores e serviços que ficaram sem uso.
-- Usuários NÃO são apagados. Tire o "--" das linhas abaixo para rodar.
-- DELETE FROM cliente;
-- DELETE FROM upload_lote;
-- DELETE FROM consultor WHERE id NOT IN (SELECT consultor_id FROM cliente);
-- DELETE FROM servico   WHERE id NOT IN (SELECT servico_id FROM contrato);
-- ---------------------------------------------------------------------
