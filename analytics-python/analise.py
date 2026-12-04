"""Estatísticas da carteira calculadas com Pandas (Ciência de Dados do plano de ensino).

1) Para cada segmento (e para a carteira inteira, na linha "Todos"): quantidade de clientes,
   faturamento total, médio, mediana e desvio padrão. Vai para a tabela estatistica_lote.
2) O painel inteiro do Dashboard (montar_paineis), já calculado para cada filtro. Vai para a tabela painel_lote.
"""
import math

import numpy as np  # Vem junto com o Pandas: usado no teste de permutação.
import pandas as pd
from scipy import stats  # Biblioteca de estatística: aqui usamos o teste de Shapiro-Wilk.

from insights import contar, gerar_insights, moeda, nomes_em_lista, percentual


def estatisticas_por_segmento(clientes: pd.DataFrame) -> pd.DataFrame:
    """Devolve uma linha por segmento + a linha "Todos", com os números do faturamento."""
    por_segmento = clientes.groupby("segmento")["faturamento_anual"].agg(
        quantidade="count",
        faturamento_total="sum",
        faturamento_medio="mean",
        faturamento_mediana="median",
        faturamento_desvio_padrao="std",  # Desvio padrão da amostra (ddof=1). Com 1 cliente só, fica vazio (NaN).
    ).reset_index()

    faturamento = clientes["faturamento_anual"]
    todos = pd.DataFrame([{
        "segmento": "Todos",
        "quantidade": int(faturamento.count()),
        "faturamento_total": faturamento.sum(),
        "faturamento_medio": faturamento.mean(),
        "faturamento_mediana": faturamento.median(),
        "faturamento_desvio_padrao": faturamento.std(),
    }])

    resultado = pd.concat([por_segmento, todos], ignore_index=True)
    numeros = ["faturamento_total", "faturamento_medio", "faturamento_mediana", "faturamento_desvio_padrao"]
    resultado[numeros] = resultado[numeros].round(2)  # Centavos, como no banco (NUMERIC com 2 casas).
    return resultado


# ===== PAINEL DA CARTEIRA: todos os números que o Dashboard mostra =====
# O navegador não calcula nada: o Python calcula aqui, o banco.py grava (tabela painel_lote)
# e o Java entrega pronto (GET /api/dashboard). Cada combinação de filtro (segmento x nível) é calculada
# na hora da carga, assim o filtro do painel só escolhe qual resultado mostrar.
NIVEIS = ["A", "B", "C"]
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


def _dinheiro(valor) -> float:
    return 0.0 if pd.isna(valor) else round(float(valor), 2)


def _resumo(faturamento: pd.Series, nomes: pd.Series | None = None) -> dict:
    """Estatísticas descritivas do faturamento de um grupo de clientes.

    - Tendência central: média e mediana.
    - Dispersão: desvio padrão (amostral, como o std() do Pandas; com 1 cliente fica 0), amplitude
      (maior - menor) e coeficiente de variação (desvio / média, em %: compara grupos de tamanhos diferentes).
    - Posição: mínimo, quartis (Q1 = 25% dos clientes faturam até ali, Q2 = mediana, Q3 = 75%) e máximo.
      Quartis pelo método linear do Pandas, o mesmo do QUARTIL.INC do Excel.
    - IQR = Q3 - Q1 (intervalo interquartil): a faixa dos 50% do meio, que os extremos não afetam.
    - Atípicos (outliers): abaixo de Q1 - 1,5 x IQR ou acima de Q3 + 1,5 x IQR (regra de Tukey, a mesma do boxplot).
      Vão com o nome do cliente, para o painel listar quem está fora da curva.
    """
    media = faturamento.mean()
    desvio = faturamento.std()
    q1, q3 = faturamento.quantile(0.25), faturamento.quantile(0.75)
    iqr = q3 - q1
    limite_inferior, limite_superior = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    dentro = faturamento[(faturamento >= limite_inferior) & (faturamento <= limite_superior)]
    fora = faturamento[(faturamento < limite_inferior) | (faturamento > limite_superior)].sort_values()

    return {
        "quantidade": int(faturamento.count()),
        "media": _dinheiro(media),
        "mediana": _dinheiro(faturamento.median()),
        "desvioPadrao": _dinheiro(desvio),
        "minimo": _dinheiro(faturamento.min()),
        "q1": _dinheiro(q1),
        "q3": _dinheiro(q3),
        "maximo": _dinheiro(faturamento.max()),
        "amplitude": _dinheiro(faturamento.max() - faturamento.min()),
        "iqr": _dinheiro(iqr),
        # Limites de Tukey. O inferior pode ser negativo: aí nenhum cliente fica abaixo (não há faturamento negativo).
        "limiteInferior": _dinheiro(limite_inferior),
        "limiteSuperior": _dinheiro(limite_superior),
        # Bigodes do boxplot: o menor e o maior valor que NÃO são atípicos (o atípico vira um ponto separado).
        "bigodeInferior": _dinheiro(dentro.min()),
        "bigodeSuperior": _dinheiro(dentro.max()),
        # Em %, com 1 casa. Sem desvio (1 cliente) ou média zero, fica 0.
        "coeficienteVariacao": 0.0 if pd.isna(desvio) or not media else round(float(desvio / media * 100), 1),
        "atipicos": [
            {"rotulo": str(nomes[indice]) if nomes is not None else "", "valor": _dinheiro(valor)}
            for indice, valor in fora.items()
        ],
    }


def _milhoes(valor: float) -> str:
    """1650000 -> "1,7" (rótulo curto do eixo do histograma, em R$ milhões)."""
    return f"{valor / 1_000_000:.1f}".rstrip("0").rstrip(".").replace(".", ",")


def leitura_da_distribuicao(r: dict) -> str:
    """Interpretação em texto das medidas de posição e dispersão (r = resultado do _resumo).

    Valores exatos (sem arredondar), para quem conferir a conta chegar ao mesmo número.
    Faixas do CV (regra comum): até 15% baixa, até 30% moderada, acima disso elevada.
    """
    if r["quantidade"] < 4:
        return "Poucos clientes neste filtro para interpretar quartis e clientes atípicos."
    cv = r["coeficienteVariacao"]
    variacao = "baixa" if cv <= 15 else "moderada" if cv <= 30 else "elevada"
    cv_texto = f"{cv:.1f}".replace(".", ",")
    partes = [
        f"A metade central dos clientes fatura entre {moeda(r['q1'])} (Q1) e {moeda(r['q3'])} (Q3); "
        f"a mediana é {moeda(r['mediana'])}.",
        f"O coeficiente de variação de {cv_texto}% indica variação {variacao} entre os clientes.",
    ]
    acima = [a["rotulo"] for a in r["atipicos"] if a["valor"] > r["limiteSuperior"]]
    abaixo = [a["rotulo"] for a in r["atipicos"] if a["valor"] < r["limiteInferior"]]
    if acima:
        um = len(acima) == 1
        partes.append(f"{len(acima)} {'cliente ultrapassa' if um else 'clientes ultrapassam'} o limite superior de "
                      f"{moeda(r['limiteSuperior'])} e {'é atípico' if um else 'são atípicos'}: {nomes_em_lista(acima)}.")
    else:
        partes.append(f"Nenhum cliente passa do limite superior de {moeda(r['limiteSuperior'])}.")
    if r["limiteInferior"] < 0:
        partes.append(f"O limite inferior é negativo ({moeda(r['limiteInferior'])}): como não existe faturamento "
                      "negativo, nenhum cliente pode ser atípico para baixo.")
    elif abaixo:
        partes.append(f"Abaixo do limite inferior de {moeda(r['limiteInferior'])}: {nomes_em_lista(abaixo)}.")
    else:
        partes.append(f"Nenhum cliente fica abaixo do limite inferior de {moeda(r['limiteInferior'])}.")
    if acima or abaixo:
        partes.append("Atípico não quer dizer problema: são clientes para analisar um a um, "
                      "como grandes contratos ou oportunidades comerciais.")
    return " ".join(partes)


# Grupos com menos clientes que isso não entram nas comparações por quartil (com 3 ou 4 valores, os quartis
# quase não dizem nada). No boxplot, esses grupos aparecem só como pontos, sem caixa (frontend: GraficoBoxplot.vue).
MINIMO_PARA_QUARTIS = 5


def comparar_grupos(grupos: list[dict], total: dict, nome_do_grupo: str) -> list[str]:
    """Frases que respondem "e daí?" para o boxplot: quem tem o maior valor típico, quem é mais e menos
    previsível e se poucos clientes grandes estão puxando a média para cima (assimetria)."""
    frases = []
    validos = [g for g in grupos if g["quantidade"] >= MINIMO_PARA_QUARTIS]
    mediana_geral = total["mediana"]

    if len(validos) >= 2:
        lider = max(validos, key=lambda g: g["mediana"])
        diferenca = percentual(lider["mediana"] - mediana_geral, mediana_geral) if mediana_geral else 0
        frases.append(f"Maior valor típico: {lider['nome']}, com mediana de {moeda(lider['mediana'])}"
                      + (f" ({diferenca}% acima da mediana geral)." if diferenca > 0 else "."))

        # Previsível = clientes parecidos entre si = menor coeficiente de variação.
        previsivel = min(validos, key=lambda g: g["coeficienteVariacao"])
        imprevisivel = max(validos, key=lambda g: g["coeficienteVariacao"])
        frases.append(f"Mais previsível: {previsivel['nome']} — metade dos clientes fica entre {moeda(previsivel['q1'])} "
                      f"e {moeda(previsivel['q3'])} (CV {_cv(previsivel)}).")
        if imprevisivel is not previsivel:
            frases.append(f"Mais imprevisível: {imprevisivel['nome']} (CV {_cv(imprevisivel)}): "
                          "vale separar estratégias por porte de cliente.")

    pequenos = [g["nome"] for g in grupos if g["quantidade"] < MINIMO_PARA_QUARTIS]
    if pequenos:
        um = len(pequenos) == 1
        frases.append(f"Grupos pequenos: {nomes_em_lista(pequenos)} {'tem' if um else 'têm'} menos de "
                      f"{MINIMO_PARA_QUARTIS} clientes e {'aparece' if um else 'aparecem'} só como pontos, sem caixa "
                      "(quartis de tão poucos valores não são confiáveis).")

    # Assimetria: média bem acima da mediana = poucos clientes grandes puxando a média.
    if mediana_geral and total["quantidade"] >= MINIMO_PARA_QUARTIS:
        puxada = percentual(total["media"] - mediana_geral, mediana_geral)
        if puxada >= 20:
            frases.append(f"Atenção à assimetria: a média ({moeda(total['media'])}) é {puxada}% maior que a mediana "
                          f"({moeda(mediana_geral)}). Poucos clientes grandes puxam a média para cima; "
                          "para o cliente típico, use a mediana.")
    return frases


def _cv(grupo: dict) -> str:
    return f"{grupo['coeficienteVariacao']:.1f}%".replace(".", ",")


def _contratacoes_por_mes(datas: pd.Series) -> list[dict]:
    """Contratações em cada mês, do primeiro ao último, incluindo os meses sem nenhuma (0)."""
    meses = pd.to_datetime(datas).dt.to_period("M")
    contagem = meses.value_counts()
    return [
        {"rotulo": f"{MESES[mes.month - 1]}/{str(mes.year)[2:]}", "quantidade": int(contagem.get(mes, 0))}
        for mes in pd.period_range(meses.min(), meses.max(), freq="M")
    ]


def _histograma(faturamento: pd.Series) -> list[dict]:
    """Faixas de faturamento do mesmo tamanho; quantidade de faixas pela regra de Sturges."""
    minimo, maximo = faturamento.min(), faturamento.max()
    faixas = max(1, math.ceil(math.log2(len(faturamento)) + 1))
    largura = (maximo - minimo) / faixas or 1
    indice = ((faturamento - minimo) // largura).clip(upper=faixas - 1).astype(int)
    contagem = indice.value_counts()
    return [
        {"rotulo": f"{_milhoes(minimo + i * largura)}–{_milhoes(minimo + (i + 1) * largura)}",
         "quantidade": int(contagem.get(i, 0))}
        for i in range(faixas)
    ]


def _por_consultor(clientes: pd.DataFrame, faturamento: pd.Series) -> list[dict]:
    """Carteira de cada consultor: quantos clientes ele atende, quanto eles faturam somados
    e quantos são de cada nível (A, B e C), para as barras empilhadas do Dashboard.

    Ordem: quem tem mais clientes primeiro (empate: maior faturamento). Pedido na aula "Dashboard Front e Back"
    (porConsultor) e na planilha de Ciência de Dados ("quantidade de clientes por consultor").
    """
    total_por_consultor = faturamento.groupby(clientes["consultor"]).sum()  # Soma o faturamento de cada consultor.
    niveis = pd.crosstab(clientes["consultor"], clientes["nivel_cliente"])  # Linhas: consultores; colunas: níveis.
    carteiras = [{**item,
                  "faturamento": _dinheiro(total_por_consultor[item["nome"]]),
                  # Sempre A, B e C, mesmo com zero (ex.: consultor sem nenhum cliente C).
                  "porNivel": {n: int(niveis.at[item["nome"], n]) if n in niveis.columns else 0 for n in NIVEIS}}
                 for item in contar(clientes["consultor"])]                # contar(): clientes de cada consultor.
    return sorted(carteiras, key=lambda c: (-c["quantidade"], -c["faturamento"]))


def _resumo_por(clientes: pd.DataFrame, coluna: str) -> list[dict]:
    grupos = clientes.groupby(coluna, sort=False)["faturamento_anual"]
    return [{"nome": str(nome), **_resumo(grupo.astype(float), clientes["nome_cliente"])} for nome, grupo in grupos]


# ===== TESTES ESTATÍSTICOS (plano de ensino e planilha "CTI Insights — Ciência de Dados") =====
# Os três devolvem o mesmo formato, para o front mostrar todos com um componente só (ResultadoTeste.vue):
#   pergunta, resposta (Sim/Não...), conclusao (em português simples), detalhe (os números do teste)
#   + os números soltos (estatistica, pValor...), para quem quiser conferir no banco.
# Todos usam a mesma ideia: p-valor menor que 0,05 = o resultado não é obra do acaso.
NIVEL_DE_SIGNIFICANCIA = 0.05  # 5%: o limite mais usado.


def _numero(valor: float, casas: int = 4) -> str:
    """0.40315 -> "0,4032" (número no formato brasileiro, para o texto do detalhe)."""
    return f"{valor:.{casas}f}".replace(".", ",")


def _p_valor(p: float) -> str:
    """p-valor em texto; muito pequeno vira "< 0,0001" (com 4 casas ele apareceria como 0)."""
    return "< 0,0001" if p < 0.0001 else _numero(p)


def teste_normalidade(faturamento: pd.Series) -> dict | None:
    """Shapiro-Wilk: o faturamento segue a curva normal (formato de sino)?

    Hipótese nula (H0): os dados são normais. Se o p-valor for menor que 0,05, rejeitamos H0.
    Serve para escolher o resumo certo: dados normais -> a média representa bem; não normais -> use a mediana.
    Acima de 5.000 valores o scipy avisa que o p-valor fica menos preciso; o resultado continua valendo como indicação.
    """
    if len(faturamento) < 3 or faturamento.nunique() == 1:
        return None  # O teste precisa de pelo menos 3 valores, e de valores diferentes entre si.

    estatistica, p_valor = stats.shapiro(faturamento)  # W perto de 1 = parecido com a curva normal.
    normal = bool(p_valor >= NIVEL_DE_SIGNIFICANCIA)

    if normal:
        conclusao = ("Não há evidência de que o faturamento fuja da curva normal (nível de significância de 5%): "
                     "ele se distribui de forma equilibrada em torno da média, que representa bem um cliente típico.")
    else:
        conclusao = ("O faturamento não é equilibrado: alguns clientes faturam bem mais (ou bem menos) que os outros. "
                     "Para saber quanto fatura um cliente típico, a mediana é mais confiável que a média.")

    return {
        "teste": "Shapiro-Wilk",
        "pergunta": "O faturamento é equilibrado?",
        "resposta": "Sim" if normal else "Não",
        "conclusao": conclusao,
        "detalhe": f"Teste de Shapiro-Wilk: p-valor {_p_valor(p_valor)} (abaixo de 0,05 = não segue a curva normal)"
                   f" · W = {_numero(estatistica)}",
        "estatistica": round(float(estatistica), 4),  # W
        "pValor": round(float(p_valor), 4),
        "normal": normal,
    }


PERMUTACOES = 10_000  # Sorteios do teste de permutação (p-valor por simulação).
SEMENTE = 2026        # Sorteio fixo: a mesma planilha sempre dá o mesmo p-valor.


def _p_valor_por_permutacao(segmentos: pd.Series, niveis: pd.Series) -> tuple[float, float]:
    """Teste de permutação do qui-quadrado: p-valor por simulação, que não depende da regra dos 5 esperados.

    Ideia: se segmento e nível não têm relação, embaralhar os níveis entre os clientes não muda nada de
    importante. O teste embaralha 10.000 vezes, calcula o χ² de cada sorteio e conta em quantos ele ficou
    tão grande quanto o real. Essa proporção é o p-valor. Devolve (χ² observado, p-valor).
    """
    seg = pd.factorize(segmentos)[0]
    niv = pd.factorize(niveis)[0]
    linhas, colunas, n = seg.max() + 1, niv.max() + 1, len(seg)
    # Totais por linha e coluna não mudam ao embaralhar: o "esperado" é o mesmo em todos os sorteios.
    esperado = (np.bincount(seg, minlength=linhas)[:, None] * np.bincount(niv, minlength=colunas)[None, :] / n).ravel()

    def qui2(tabelas: np.ndarray) -> np.ndarray:  # Uma tabela (achatada) por linha da matriz.
        return ((tabelas - esperado) ** 2 / esperado).sum(axis=1)

    observado = qui2(np.bincount(seg * colunas + niv, minlength=linhas * colunas)[None, :])[0]

    gerador = np.random.default_rng(SEMENTE)
    lote = max(1, min(PERMUTACOES, 2_000_000 // n))  # Em lotes, para planilhas grandes não ocuparem muita memória.
    maiores, feitos = 0, 0
    while feitos < PERMUTACOES:
        qtd = min(lote, PERMUTACOES - feitos)
        sorteados = gerador.permuted(np.tile(niv, (qtd, 1)), axis=1)      # Níveis embaralhados, um sorteio por linha.
        celulas = seg * colunas + sorteados + np.arange(qtd)[:, None] * (linhas * colunas)
        tabelas = np.bincount(celulas.ravel(), minlength=qtd * linhas * colunas).reshape(qtd, -1)
        maiores += int((qui2(tabelas) >= observado - 1e-9).sum())
        feitos += qtd
    return float(observado), (maiores + 1) / (PERMUTACOES + 1)  # +1: o próprio resultado real conta como um sorteio.


def teste_qui_quadrado(clientes: pd.DataFrame) -> dict | None:
    """Qui-quadrado: o nível do cliente (A/B/C) depende do segmento?

    Monta a tabela de contagem segmento x nível (pd.crosstab) e compara com o que se esperaria se os níveis
    se espalhassem igual em todos os segmentos. Hipótese nula (H0): segmento e nível são independentes.
    p-valor menor que 0,05 -> rejeitamos H0: há evidência de que o nível depende do segmento.
    p-valor maior -> NÃO rejeitamos H0. Isso não prova que não há relação: só que os dados não mostram evidência.

    Regra do teste: cada casa da tabela deveria esperar pelo menos 5 clientes. Com bases pequenas isso falha
    (ex.: 32 clientes em 6 segmentos x 3 níveis). Nesse caso a decisão usa o p-valor do teste de permutação,
    que não depende dessa regra (o teste exato de Fisher só existe para tabelas 2 x 2 no SciPy).
    """
    tabela = pd.crosstab(clientes["segmento"], clientes["nivel_cliente"])  # Linhas: segmentos; colunas: níveis.
    if tabela.shape[0] < 2 or tabela.shape[1] < 2:
        return None  # Precisa de pelo menos 2 segmentos e 2 níveis (ex.: com o filtro de um segmento só, não há o que comparar).

    qui2, p_valor, graus_liberdade, esperado = stats.chi2_contingency(tabela)
    casas_baixas = int((esperado < 5).sum())
    confiavel = casas_baixas == 0

    p_permutacao = None
    if not confiavel:
        _, p_permutacao = _p_valor_por_permutacao(clientes["segmento"], clientes["nivel_cliente"])
    p_decisao = p_valor if confiavel else p_permutacao
    depende = bool(p_decisao < NIVEL_DE_SIGNIFICANCIA)

    if depende:
        resposta = "Sim"
        conclusao = ("Há evidência estatística (nível de significância de 5%) de que a proporção de clientes "
                     "A, B e C muda conforme o segmento.")
    else:
        resposta = "Sem evidência"
        conclusao = ("Não foi encontrada evidência estatística suficiente de associação entre segmento e nível do "
                     "cliente, considerando o nível de significância de 5%. Isso não prova que não existe relação: "
                     "com poucos clientes, o teste tem pouca força para detectá-la.")
    if not confiavel:
        sorteios = f"{PERMUTACOES:,}".replace(",", ".")  # 10000 -> "10.000"
        conclusao += (f" Como {casas_baixas} de {esperado.size} casas da tabela esperavam menos de 5 clientes, "
                      f"o p-valor foi calculado por simulação (teste de permutação, {sorteios} sorteios), "
                      "que não depende dessa regra.")

    detalhe = (f"Teste Qui-quadrado: χ² = {_numero(qui2, 2)} · {int(graus_liberdade)} graus de liberdade"
               f" · p-valor {_p_valor(p_valor)}")
    if not confiavel:
        detalhe += (f" (aproximação pouco confiável: {casas_baixas} de {esperado.size} casas com esperado < 5)"
                    f" · p-valor por permutação {_p_valor(p_permutacao)}")
    detalhe += " · abaixo de 0,05 = há evidência de associação"

    return {
        "teste": "Qui-quadrado",
        "pergunta": "O nível do cliente depende do segmento?",
        "resposta": resposta,
        "conclusao": conclusao,
        "detalhe": detalhe,
        "estatistica": round(float(qui2), 4),  # χ²: quanto maior, mais a tabela real foge da "esperada".
        "pValor": round(float(p_valor), 4),    # p-valor da aproximação do qui-quadrado (SciPy).
        "pValorPermutacao": None if p_permutacao is None else round(float(p_permutacao), 4),
        "grausLiberdade": int(graus_liberdade),  # (nº de segmentos - 1) x (nº de níveis - 1)
        "casasComEsperadoBaixo": casas_baixas,
        "casas": int(esperado.size),
        "depende": depende,
        "confiavel": confiavel,
    }


def correlacao_servicos_faturamento(qtd_servicos: pd.Series, faturamento: pd.Series) -> dict | None:
    """Correlação de Pearson: quem contrata mais serviços fatura mais?

    r vai de -1 a 1: perto de 1 = os dois sobem juntos; perto de -1 = um sobe e o outro desce; perto de 0 = sem relação.
    Força (regra comum): abaixo de 0,3 fraca, até 0,7 moderada, acima forte.
    O p-valor diz se a relação é real ou pode ser acaso. Correlação não prova causa: só mostra que andam juntos.
    """
    if len(faturamento) < 3 or qtd_servicos.nunique() == 1 or faturamento.nunique() == 1:
        return None  # Com 2 clientes, ou todos com o mesmo valor, não dá para medir.

    r, p_valor = stats.pearsonr(qtd_servicos, faturamento)
    significativa = bool(p_valor < NIVEL_DE_SIGNIFICANCIA)
    forca = "fraca" if abs(r) < 0.3 else "moderada" if abs(r) < 0.7 else "forte"

    if not significativa:
        resposta = "Sem relação clara"
        conclusao = ("Não foi encontrada evidência estatística de relação entre a quantidade de serviços e o "
                     "faturamento destes clientes (nível de significância de 5%).")
    elif r > 0:
        resposta = "Sim"
        conclusao = (f"Sim, com relação {forca}: em geral, quem fatura mais contrata mais serviços. "
                     "Isso mostra associação, não causa: não quer dizer que contratar mais serviços faz o "
                     "faturamento subir (pode ser, por exemplo, que empresas maiores precisem de mais serviços).")
    else:
        resposta = "Não, ao contrário"
        conclusao = (f"Ao contrário, com relação {forca}: quem fatura mais tende a contratar menos serviços. "
                     "Isso mostra associação, não causa.")

    return {
        "teste": "Correlação de Pearson",
        "pergunta": "Quem contrata mais serviços fatura mais?",
        "resposta": resposta,
        "conclusao": conclusao,
        "detalhe": f"Correlação de Pearson: r = {_numero(r, 2)} (de -1 a 1; perto de 0 = sem relação)"
                   f" · p-valor {_p_valor(p_valor)}",
        "r": round(float(r), 4),
        "pValor": round(float(p_valor), 4),
        "forca": forca,
        "significativa": significativa,
    }


def montar_painel(clientes: pd.DataFrame) -> dict:
    """Tudo o que o Dashboard desenha, já calculado, para um grupo de clientes."""
    total = len(clientes)
    if not total:
        return {"quantidade": 0}

    faturamento = clientes["faturamento_anual"].astype(float)
    qtd_servicos = clientes["servicos"].apply(len)
    servicos = pd.Series([s for lista in clientes["servicos"] for s in lista], dtype=object)

    por_segmento = [{**s, "percentual": percentual(s["quantidade"], total)} for s in contar(clientes["segmento"])]
    por_nivel = []
    for nivel in NIVEIS:
        quantidade = int((clientes["nivel_cliente"] == nivel).sum())
        por_nivel.append({"nivel": nivel, "quantidade": quantidade, "percentual": percentual(quantidade, total)})

    resumo_segmento = sorted(_resumo_por(clientes, "segmento"), key=lambda g: -g["media"])
    resumo_nivel = sorted(_resumo_por(clientes, "nivel_cliente"), key=lambda g: g["nome"])
    resumo_total = _resumo(faturamento, clientes["nome_cliente"])

    return {
        "quantidade": total,
        "indicadores": {
            "faturamentoTotal": _dinheiro(faturamento.sum()),
            "faturamentoMedio": _dinheiro(faturamento.mean()),
            "faturamentoMediana": _dinheiro(faturamento.median()),
            "desvioPadrao": _dinheiro(faturamento.std()),
            "servicosPorCliente": round(float(qtd_servicos.mean()), 1),
        },
        "porSegmento": por_segmento,
        "porConsultor": _por_consultor(clientes, faturamento),
        "porNivel": por_nivel,
        "contratacoesPorMes": _contratacoes_por_mes(clientes["data_contratacao"]),
        "servicos": contar(servicos) if len(servicos) else [],
        "dispersao": [
            {"rotulo": nome, "servicos": int(qtd), "faturamento": _dinheiro(fat), "segmento": segmento, "nivel": nivel}
            for nome, qtd, fat, segmento, nivel in zip(clientes["nome_cliente"], qtd_servicos, faturamento,
                                                       clientes["segmento"], clientes["nivel_cliente"])
        ],
        "histograma": _histograma(faturamento),
        "resumo": {"segmento": resumo_segmento, "nivel": resumo_nivel, "total": resumo_total,
                   "leitura": leitura_da_distribuicao(resumo_total),  # Interpretação em texto das medidas.
                   # Comparação entre os grupos, mostrada embaixo do boxplot (uma para cada agrupamento da tela).
                   "comparacaoSegmento": comparar_grupos(resumo_segmento, resumo_total, "segmento"),
                   "comparacaoNivel": comparar_grupos(resumo_nivel, resumo_total, "nível")},
        # Testes estatísticos interpretados (None quando o grupo filtrado não permite o teste).
        "normalidade": teste_normalidade(faturamento),                             # Shapiro-Wilk
        "quiQuadrado": teste_qui_quadrado(clientes),                               # segmento x nível
        "correlacao": correlacao_servicos_faturamento(qtd_servicos, faturamento),  # serviços x faturamento
        "insights": gerar_insights(clientes),
    }


def montar_paineis(clientes: pd.DataFrame) -> dict[tuple[str, str], dict]:
    """Um painel por combinação de filtro: (segmento, nível), com "" = todos. Só as combinações com clientes."""
    paineis = {}
    for segmento in [""] + sorted(clientes["segmento"].unique()):
        for nivel in [""] + NIVEIS:
            filtro = pd.Series(True, index=clientes.index)
            if segmento:
                filtro &= clientes["segmento"] == segmento
            if nivel:
                filtro &= clientes["nivel_cliente"] == nivel
            if filtro.any():
                paineis[(segmento, nivel)] = montar_painel(clientes[filtro])
    return paineis
