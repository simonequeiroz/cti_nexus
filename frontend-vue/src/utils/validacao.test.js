// Testes das regras do dicionário de dados. Rodar com: npm test
import { describe, it, expect } from 'vitest'
import { validarLinhas, emailValido, motivoDoAjuste } from './validacao'

// Linha válida de base; cada teste muda só o que precisa.
function linha(alteracoes = {}) {
  return {
    codigo_cliente: 'CTI001',
    nome_cliente: 'Metalúrgica Horizonte',
    consultor: 'Ana Souza',
    segmento: 'Indústria',
    nivel_cliente: 'A',
    faturamento_anual: 1850000,
    servicos_contratados: 'Internet Dedicada;Firewall',
    data_contratacao: '15/01/2025',
    cidade: 'Campinas',
    uf: 'SP',
    ...alteracoes
  }
}

function problemasDe(alteracoes) {
  return validarLinhas([linha(alteracoes)]).ocorrencias.map(o => `${o.campo}: ${o.tipo}`)
}

describe('padronização', () => {
  it('aceita vírgula entre os serviços, além do ponto e vírgula', () => {
    const [cliente] = validarLinhas([linha({ servicos_contratados: 'Internet Dedicada, Link Empresarial' })]).validos
    expect(cliente.servicos_contratados).toBe('Internet Dedicada;Link Empresarial')
  })

  it('unifica as variações de segmento', () => {
    const { validos } = validarLinhas(['IND.', 'Industria', 'INDUSTRIA', ' indústria '].map((segmento, i) => linha({ codigo_cliente: `CTI00${i}`, segmento })))
    expect(validos.map(v => v.segmento)).toEqual(['Indústria', 'Indústria', 'Indústria', 'Indústria'])
  })

  it('corrige maiúsculas, espaços extras, nível, UF e serviços', () => {
    const [cliente] = validarLinhas([linha({
      nome_cliente: 'METALÚRGICA  HORIZONTE', consultor: 'ANA SOUZA', nivel_cliente: 'a',
      uf: 'sp', cidade: 'campinas', servicos_contratados: 'MPLS ; Firewall', codigo_cliente: 'cti001'
    })]).validos
    expect(cliente).toMatchObject({
      nome_cliente: 'Metalúrgica Horizonte', consultor: 'Ana Souza', nivel_cliente: 'A',
      uf: 'SP', cidade: 'Campinas', servicos_contratados: 'MPLS;Firewall', codigo_cliente: 'CTI001'
    })
  })

  it('não estraga nome de empresa já escrito certo (com sigla)', () => {
    expect(validarLinhas([linha({ nome_cliente: 'Tech CTI Brasil' })]).validos[0].nome_cliente).toBe('Tech CTI Brasil')
  })

  it('converte faturamento em texto brasileiro para número', () => {
    expect(validarLinhas([linha({ faturamento_anual: 'R$ 1.850.000,00' })]).validos[0].faturamento_anual).toBe(1850000)
  })

  it('classifica o motivo de cada ajuste automático', () => {
    expect(motivoDoAjuste('nome_cliente', '  Transportes Rápido  ', 'Transportes Rápido')).toBe('Espaços extras')
    expect(motivoDoAjuste('consultor', 'CARLOS LIMA', 'Carlos Lima')).toBe('Maiúsculas e minúsculas')
    expect(motivoDoAjuste('segmento', 'ind.', 'Indústria')).toBe('Escrita padronizada')
    expect(motivoDoAjuste('faturamento_anual', 'R$ 98.000,00', '98000')).toBe('Formato do valor')
    const { padronizacoes } = validarLinhas([linha({ nome_cliente: ' Metalúrgica Horizonte ' })])
    expect(padronizacoes).toEqual([{ linha: 2, campo: 'nome_cliente', antes: ' Metalúrgica Horizonte ', depois: 'Metalúrgica Horizonte', motivo: 'Espaços extras' }])
  })

  it('registra o antes e depois de cada padronização', () => {
    const { padronizacoes } = validarLinhas([linha({ segmento: 'IND.' })])
    expect(padronizacoes).toEqual([{ linha: 2, campo: 'segmento', antes: 'IND.', depois: 'Indústria', motivo: 'Escrita padronizada' }])
  })
})

describe('regras do dicionário de dados', () => {
  it('aceita uma linha correta', () => {
    expect(problemasDe({})).toEqual([])
  })

  it('aponta campos obrigatórios vazios', () => {
    expect(problemasDe({ nome_cliente: '' })).toEqual(['nome_cliente: Campo vazio'])
    expect(problemasDe({ consultor: '   ' })).toEqual(['consultor: Campo vazio'])
    expect(problemasDe({ servicos_contratados: '' })).toEqual(['servicos_contratados: Campo vazio'])
    expect(problemasDe({ faturamento_anual: '' })).toEqual(['faturamento_anual: Campo vazio'])
  })

  it('deixa cidade e UF opcionais', () => {
    expect(problemasDe({ cidade: '', uf: '' })).toEqual([])
  })

  it('exige UF com 2 letras quando preenchida', () => {
    expect(problemasDe({ uf: 'São Paulo' })).toEqual(['uf: Fora do padrão'])
  })

  it('aceita só os segmentos da lista', () => {
    expect(problemasDe({ segmento: 'Tech' })).toEqual(['segmento: Fora do padrão'])
  })

  it('aceita só os níveis A, B e C', () => {
    expect(problemasDe({ nivel_cliente: 'E' })).toEqual(['nivel_cliente: Fora do padrão'])
    expect(problemasDe({ nivel_cliente: '' })).toEqual(['nivel_cliente: Campo vazio'])
  })

  it('recusa faturamento zero, negativo ou não numérico', () => {
    expect(problemasDe({ faturamento_anual: 0 })).toEqual(['faturamento_anual: Valor inválido'])
    expect(problemasDe({ faturamento_anual: -1000 })).toEqual(['faturamento_anual: Valor inválido'])
    expect(problemasDe({ faturamento_anual: 'mil reais' })).toEqual(['faturamento_anual: Valor inválido'])
  })

  it('recusa data que não existe no calendário', () => {
    expect(problemasDe({ data_contratacao: '31/02/2026' })).toEqual(['data_contratacao: Valor inválido'])
    expect(problemasDe({ data_contratacao: '2026-13-40' })).toEqual(['data_contratacao: Valor inválido'])
  })

  it('aceita data no formato do Excel (número de dias)', () => {
    expect(validarLinhas([linha({ data_contratacao: 45672 })]).validos[0].data_contratacao).toBe('15/01/2025')
  })

  it('aponta código duplicado a partir da segunda ocorrência', () => {
    const resultado = validarLinhas([linha(), linha({ nome_cliente: 'Outra Empresa' })])
    expect(resultado.validos).toHaveLength(1)
    expect(resultado.erros).toEqual(['Linha 3: Código do cliente repetido (já aparece na linha 2)'])
  })

  it('código digitado igual ao de uma linha mais abaixo: o erro fica na linha corrigida', () => {
    const planilha = [linha({ codigo_cliente: 'CTI009' }), linha({ codigo_cliente: 'CTI009', nome_cliente: 'Outra Empresa' })]
    const resultado = validarLinhas(planilha, { linhasComCodigoEditado: new Set([2]) })
    expect(resultado.validos.map(v => v.nome_cliente)).toEqual(['Outra Empresa'])
    expect(resultado.erros).toEqual(['Linha 2: Código do cliente repetido (já aparece na linha 3)'])
  })

  it('código digitado que já está no banco para OUTRO cliente é recusado', () => {
    const codigosDoBanco = new Map([['CTI001', 'Rede Farma']])
    const resultado = validarLinhas([linha()], { linhasComCodigoEditado: new Set([2]), codigosDoBanco })
    expect(resultado.validos).toHaveLength(0)
    expect(resultado.ocorrencias[0]).toMatchObject({ campo: 'codigo_cliente', tipo: 'Código repetido' })
    expect(resultado.ocorrencias[0].descricao).toContain('já cadastrado para Rede Farma')
  })

  it('código digitado que já é deste mesmo cliente no banco é aceito (sem diferenciar maiúsculas e acentos)', () => {
    const codigosDoBanco = new Map([['CTI001', 'METALURGICA HORIZONTE']])
    const resultado = validarLinhas([linha()], { linhasComCodigoEditado: new Set([2]), codigosDoBanco })
    expect(resultado.validos).toHaveLength(1)
    expect(resultado.ocorrencias).toHaveLength(0)
  })

  it('código que veio na planilha e já está no banco continua valendo (carga nova atualiza o cliente)', () => {
    const codigosDoBanco = new Map([['CTI001', 'Metalúrgica Horizonte']])
    expect(validarLinhas([linha()], { codigosDoBanco }).validos).toHaveLength(1)
  })

  it('deixa o e-mail opcional, mas confere o formato quando preenchido', () => {
    expect(problemasDe({ email: '' })).toEqual([])
    expect(problemasDe({ email: 'contato@empresa.com.br' })).toEqual([])
    for (const email of ['contato@', 'contato@empresa', 'contato empresa@x.com', 'contato@@x.com', 'contato..a@x.com']) {
      expect(problemasDe({ email })).toEqual(['email: E-mail inválido'])
    }
  })

  it('padroniza o e-mail (espaços e maiúsculas)', () => {
    const { validos } = validarLinhas([linha({ email: ' Contato@Empresa.COM.br ' })])
    expect(validos[0].email).toBe('contato@empresa.com.br')
    expect(emailValido('ana.souza+cti@empresa.com.br')).toBe(true)
  })

  it('numera as linhas como no Excel (cabeçalho na linha 1)', () => {
    const { ocorrencias } = validarLinhas([linha(), linha({ codigo_cliente: 'CTI002', nivel_cliente: 'X' })])
    expect(ocorrencias[0].linha).toBe(3)
  })
})
