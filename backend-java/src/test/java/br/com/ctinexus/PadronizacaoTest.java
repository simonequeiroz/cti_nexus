package br.com.ctinexus;

import br.com.ctinexus.service.Padronizacao;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

// Padronização dos serviços: as mesmas regras do front (normalizacao.js) e do Python (limpeza.py).
class PadronizacaoTest {

    @Test
    void servicosAceitamPontoEVirgulaOuVirgula() {
        assertEquals("MPLS;Firewall", Padronizacao.servicos("MPLS ; Firewall"));
        assertEquals("Internet Dedicada;Link Empresarial", Padronizacao.servicos("Internet Dedicada, Link Empresarial"));
        assertEquals("Cloud", Padronizacao.servicos(" Cloud ;, "));
    }

    @Test
    void mesmoNomeIgnoraMaiusculasAcentosEEspacos() {
        assertTrue(Padronizacao.mesmoNome("FABRICA NACIONAL - FILIAL", " Fábrica  Nacional - Filial "));
        assertFalse(Padronizacao.mesmoNome("Fábrica Nacional", "Fábrica Nacional - Filial"));
        assertFalse(Padronizacao.mesmoNome("", ""));  // Sem nome não dá para dizer que é o mesmo cliente.
    }
}
