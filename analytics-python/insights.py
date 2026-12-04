"""Insights (conclusões em texto simples) do Painel da carteira, calculados com Pandas.

Cada insight segue a classe Insight do plano: titulo, descricao, tipo e prioridade (Alta, Média, Baixa).
O front só mostra: os 3 primeiros vão para o topo do painel e o resto para a lista "Outras conclusões".
"""
import pandas as pd

ORDEM_DA_PRIORIDADE = {"Alta": 0, "Média": 1, "Baixa": 2}


def percentual(parte: float, total: float) -> int:
    """Porcentagem inteira, arredondando 0,5 para cima (como o Math.round do JavaScript)."""
    return int(parte / total * 100 + 0.5) if total else 0


def moeda_compacta(valor: float) -> str:
    """Valor em reais curto, sempre com 1 casa: 2373500 -> "R$ 2,4 mi"; 350000 -> "R$ 350,0 mil"."""
    for limite, sufixo in ((1e9, " bi"), (1e6, " mi"), (1e3, " mil")):
        if abs(valor) >= limite:
            return f"R$ {valor / limite:.1f}{sufixo}".replace(".", ",")
    return f"R$ {valor:.1f}".replace(".", ",")


def moeda(valor: float) -> str:
    """Valor em reais exato, no formato brasileiro: 6643750 -> "R$ 6.643.750,00"; -2606250 -> "-R$ 2.606.250,00".

    Usado quando o arredondamento atrapalha a conferência (ex.: limites dos atípicos calculados a partir dos quartis).
    """
    texto = f"{abs(valor):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{'-' if valor < 0 else ''}R$ {texto}"


def nomes_em_lista(nomes: list[str]) -> str:
    """["A"] -> "A"; ["A", "B"] -> "A e B"; ["A", "B", "C"] -> "A, B e C"."""
    return nomes[0] if len(nomes) == 1 else f"{', '.join(nomes[:-1])} e {nomes[-1]}"


def contar(serie: pd.Series) -> list[dict]:
    """Conta quantas vezes cada valor aparece, do mais frequente para o menos (empate: quem apareceu primeiro)."""
    contagem = serie.value_counts(sort=False)  # Ordem em que cada valor apareceu.
    itens = [{"nome": str(nome), "quantidade": int(qtd)} for nome, qtd in contagem.items()]
    return sorted(itens, key=lambda item: -item["quantidade"])  # sorted() mantém a ordem dos empates.


def gerar_insights(clientes: pd.DataFrame) -> list[dict]:
    """Conclusões sobre os clientes (já filtrados por segmento/nível), da mais para a menos importante.

    Diagnóstico gerencial: cada conclusão tem três partes.
      descricao   -> o que foi identificado (o fato, com os números)
      significado -> o que isso quer dizer para a CTI
      acao        -> o que o gestor pode fazer (sugestão, não ordem: quem conhece os clientes decide)
    """
    total = len(clientes)
    if not total:
        return []

    insights = []
    faturamento = clientes["faturamento_anual"].astype(float)
    faturamento_total = faturamento.sum()
    media_geral = faturamento.mean()
    qtd_servicos = clientes["servicos"].apply(len)

    # 1. Segmento com mais clientes.
    lider = contar(clientes["segmento"])[0]
    fatia = percentual(lider["quantidade"], total)
    insights.append({
        "titulo": f"{lider['nome']} lidera a carteira",
        "descricao": f"{lider['nome']} concentra {fatia}% dos clientes ({lider['quantidade']} de {total}).",
        "significado": f"A carteira depende mais do segmento {lider['nome']}: uma crise ou um concorrente forte nesse segmento pesa mais no resultado.",
        "acao": f"Acompanhar de perto os clientes do segmento {lider['nome']} e buscar clientes nos segmentos com pouca presença, para equilibrar a carteira.",
        "tipo": "Segmento",
        "prioridade": "Alta" if fatia >= 30 else "Média",
    })

    # 2. Segmento com maior faturamento médio.
    por_segmento = (clientes.assign(fat=faturamento).groupby("segmento", sort=False)["fat"]
                    .agg(["mean", "std", "count"]).sort_values("mean", ascending=False, kind="stable"))
    mais_rentavel = por_segmento.index[0]
    media_rentavel = por_segmento["mean"].iloc[0]
    acima = round((media_rentavel - media_geral) / media_geral * 100) if media_geral else 0
    if len(por_segmento) > 1 and acima > 0:
        insights.append({
            "titulo": f"{mais_rentavel} tem o maior faturamento médio",
            "descricao": (f"Média de {moeda_compacta(media_rentavel)} por cliente, {acima}% acima da média geral "
                          f"({moeda_compacta(media_geral)})."),
            "significado": f"Clientes do segmento {mais_rentavel} tendem a ser contas maiores, mas a média pode ser puxada por poucos clientes grandes.",
            "acao": f"Conferir a mediana do segmento {mais_rentavel} nas estatísticas antes de priorizar o segmento na busca por novos clientes.",
            "tipo": "Faturamento",
            "prioridade": "Alta" if acima >= 30 else "Média",
        })

    # 3. Nível A: participação na carteira x participação no faturamento.
    nivel_a = clientes["nivel_cliente"] == "A"
    if nivel_a.any():
        fatia_clientes = percentual(int(nivel_a.sum()), total)
        fatia_faturamento = percentual(faturamento[nivel_a].sum(), faturamento_total)
        insights.append({
            "titulo": "Peso dos clientes nível A",
            "descricao": (f"Clientes A são {fatia_clientes}% da carteira e respondem por "
                          f"{fatia_faturamento}% do faturamento."),
            **({"significado": "Poucos clientes geram a maior parte da receita: perder um cliente A pesa muito mais que perder um B ou C.",
                "acao": "Dar atendimento prioritário aos clientes A e acompanhar de perto as renovações de contrato."}
               if fatia_faturamento > fatia_clientes else
               {"significado": "Os clientes A não pesam mais no faturamento do que pesam em quantidade.",
                "acao": "Rever o critério usado para classificar os clientes em A, B e C."}),
            "tipo": "Nível",
            "prioridade": "Alta" if fatia_faturamento - fatia_clientes >= 20 else "Média",
        })

    # 4. Serviço mais contratado.
    servicos = contar(pd.Series([s for lista in clientes["servicos"] for s in lista], dtype=object))
    if servicos:
        servico = servicos[0]
        insights.append({
            "titulo": f"{servico['nome']} é o serviço mais contratado",
            "descricao": (f"Aparece em {servico['quantidade']} de {total} clientes "
                          f"({percentual(servico['quantidade'], total)}%)."),
            "significado": f"{servico['nome']} é a porta de entrada mais comum dos clientes.",
            "acao": f"Usar {servico['nome']} como base de ofertas combinadas com outros serviços.",
            "tipo": "Serviço",
            "prioridade": "Média",
        })

    # 5. Oportunidade de venda cruzada: clientes com um único serviço.
    com_um = int((qtd_servicos == 1).sum())
    if com_um:
        insights.append({
            "titulo": "Oportunidade de venda cruzada",
            "descricao": f"{com_um} clientes ({percentual(com_um, total)}%) contratam apenas um serviço.",
            "significado": "Esses clientes já confiam na CTI, mas usam só uma parte do que ela oferece.",
            "acao": "Montar a lista desses clientes para os consultores oferecerem um segundo serviço.",
            "tipo": "Serviço",
            "prioridade": "Alta" if percentual(com_um, total) >= 40 else "Média",
        })

    # 6. Concentração: quanto do faturamento está nos 25% maiores clientes (acima do 3º quartil).
    if total >= 4:
        q3 = faturamento.quantile(0.75)
        maiores = faturamento[faturamento >= q3]
        insights.append({
            "titulo": "Concentração do faturamento",
            "descricao": (f"Os {len(maiores)} maiores clientes (acima de {moeda_compacta(q3)}) somam "
                          f"{percentual(maiores.sum(), faturamento_total)}% do faturamento."),
            "significado": "A receita depende de poucas contas: perder uma delas tem impacto grande.",
            "acao": "Priorizar o relacionamento com essas contas e buscar novos clientes de porte médio, para diluir o risco.",
            "tipo": "Faturamento",
            "prioridade": "Média",
        })

    # 7. Clientes atípicos (regra de Tukey): fora de Q1 - 1,5 x IQR ou Q3 + 1,5 x IQR.
    # Atípico não é problema: pode ser um grande contrato ou uma oportunidade. O sistema só sinaliza para análise.
    if total >= 4:
        q1, q3 = faturamento.quantile(0.25), faturamento.quantile(0.75)
        limite_superior = q3 + 1.5 * (q3 - q1)
        limite_inferior = q1 - 1.5 * (q3 - q1)
        acima_do_limite = clientes.loc[faturamento > limite_superior, "nome_cliente"].astype(str).tolist()
        abaixo_do_limite = clientes.loc[faturamento < limite_inferior, "nome_cliente"].astype(str).tolist()
        if acima_do_limite:
            verbo = "fatura" if len(acima_do_limite) == 1 else "faturam"
            insights.append({
                "titulo": "Clientes muito acima da curva",
                "descricao": (f"{nomes_em_lista(acima_do_limite)} {verbo} acima de {moeda(limite_superior)} "
                              "(Q3 + 1,5 × IQR)."),
                "significado": "São contas fora do padrão da carteira. Não é um problema: podem ser grandes contratos ou oportunidades.",
                "acao": "Analisar cada uma: confirmar os valores e ver se há espaço para oferecer mais serviços.",
                "tipo": "Faturamento",
                "prioridade": "Média",
            })
        if abaixo_do_limite:
            verbo = "fatura" if len(abaixo_do_limite) == 1 else "faturam"
            insights.append({
                "titulo": "Clientes muito abaixo da curva",
                "descricao": (f"{nomes_em_lista(abaixo_do_limite)} {verbo} abaixo de {moeda(limite_inferior)} "
                              "(Q1 − 1,5 × IQR)."),
                "significado": "Faturam muito menos que o restante da carteira.",
                "acao": "Conferir se o valor foi lançado certo e avaliar o potencial de crescimento dessas contas.",
                "tipo": "Faturamento",
                "prioridade": "Média",
            })

    # 8. Assimetria: média bem acima da mediana = poucos clientes de faturamento alto puxando a média.
    mediana_geral = faturamento.median()
    if total >= 5 and mediana_geral:
        puxada = percentual(media_geral - mediana_geral, mediana_geral)
        if puxada >= 20:
            cv_geral = f"{faturamento.std() / media_geral * 100:.1f}".replace(".", ",")
            insights.append({
                "titulo": "Média puxada por clientes grandes",
                "descricao": (f"A média ({moeda_compacta(media_geral)}) é {puxada}% maior que a mediana "
                              f"({moeda_compacta(mediana_geral)}): poucos clientes de faturamento alto puxam a média. "
                              f"O coeficiente de variação de {cv_geral}% mostra clientes muito diferentes entre si."),
                "significado": "A média não representa o cliente típico: o cliente comum fatura perto da mediana.",
                "acao": "Usar a mediana, e não a média, em metas e comparações entre clientes.",
                "tipo": "Faturamento",
                "prioridade": "Média",
            })

    # 9. Segmento mais heterogêneo (maior coeficiente de variação = desvio padrão / média).
    grupos = por_segmento[por_segmento["count"] >= 3]
    if len(grupos):
        cv = (grupos["std"] / grupos["mean"]).fillna(0).sort_values(ascending=False, kind="stable")
        if cv.iloc[0] >= 0.5:
            insights.append({
                "titulo": f"Clientes de {cv.index[0]} são muito diferentes entre si",
                "descricao": f"O desvio padrão do faturamento é {round(cv.iloc[0] * 100)}% da média do segmento.",
                "significado": f"No segmento {cv.index[0]} há clientes pequenos e grandes misturados.",
                "acao": f"Separar estratégias por porte dentro do segmento {cv.index[0]}.",
                "tipo": "Faturamento",
                "prioridade": "Baixa",
            })

    # Transparência: base pequena limita as conclusões (pedido no plano do projeto).
    if total < 30:
        insights.append({
            "titulo": "Base pequena",
            "descricao": f"A análise usa {total} clientes válidos.",
            "significado": "Com poucos clientes, alguns a mais ou a menos podem mudar as conclusões.",
            "acao": "Usar como indicação, não como regra, e repetir a análise quando houver mais dados.",
            "tipo": "Qualidade dos dados",
            "prioridade": "Baixa",
        })

    return sorted(insights, key=lambda i: ORDEM_DA_PRIORIDADE[i["prioridade"]])  # Mais importante primeiro.
