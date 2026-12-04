package br.com.ctinexus.controller;

import br.com.ctinexus.service.PythonEtlService;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.Map;

// Teste rápido da aula: GET http://localhost:8080/api/health -> {"status":"ok"}. Público (sem token).
// Serve para saber se o back-end está ligado (e, no Render, para o serviço de monitoramento).
@RestController
public class SaudeController {

    private final PythonEtlService pythonEtl;

    public SaudeController(PythonEtlService pythonEtl) {
        this.pythonEtl = pythonEtl;
    }

    @GetMapping("/api/health")
    public Map<String, String> saude() {
        return Map.of("status", "ok");
    }

    // GET /api/health/analise -> acorda o Python em segundo plano e responde na hora. Exige login.
    // O front chama no login e ao abrir uma planilha, para o "Liberar" não esperar o Python ligar.
    @GetMapping("/api/health/analise")
    public Map<String, String> acordarAnalise() {
        pythonEtl.acordar();
        return Map.of("status", "acordando");
    }
}
