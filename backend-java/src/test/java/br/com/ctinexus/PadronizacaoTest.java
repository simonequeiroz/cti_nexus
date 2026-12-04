package br.com.ctinexus;

import br.com.ctinexus.service.Padronizacao;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;

// Padronização dos serviços: as mesmas regras do front (normalizacao.js) e do Python (limpeza.py).
class PadronizacaoTest {

    @Test
    void servicosAceitamPontoEVirgulaOuVirgula() {
        assertEquals("MPLS;Firewall", Padronizacao.servicos("MPLS ; Firewall"));
        assertEquals("Internet Dedicada;Link Empresarial", Padronizacao.servicos("Internet Dedicada, Link Empresarial"));
        assertEquals("Cloud", Padronizacao.servicos(" Cloud ;, "));
    }
}
