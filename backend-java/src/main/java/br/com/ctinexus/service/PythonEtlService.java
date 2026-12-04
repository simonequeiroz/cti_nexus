package br.com.ctinexus.service;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.client.JdkClientHttpRequestFactory;
import org.springframework.stereotype.Service;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientResponseException;

import java.net.http.HttpClient;
import java.time.Duration;
import java.util.Map;
import java.util.concurrent.CompletableFuture;

// A ponte com o Python (slide "PythonEtlService"): faz POST /etl com as linhas válidas.
// O Java não grava nada da planilha: quem limpa, calcula e grava no banco é o analytics-python/api.py.
@Service
public class PythonEtlService {

    private static final Logger log = LoggerFactory.getLogger(PythonEtlService.class);

    private final RestClient http;   // Cliente HTTP do Spring (faz a chamada e converte o Map em JSON sozinho).
    private final String url;        // Ex.: http://localhost:8000/etl
    private final String chave;      // Chave combinada com o Python (cabeçalho X-ETL-Key).
    private final String urlSaude;   // Ex.: http://localhost:8000/health (para acordar o Python).

    public PythonEtlService(@Value("${etl.url}") String url, @Value("${etl.chave}") String chave) {
        this.url = url;
        // strip(): tira espaços e quebras de linha das pontas. Um espaço colado sem querer no Render dava erro 401.
        this.chave = chave == null ? "" : chave.strip();
        this.urlSaude = url.replaceFirst("/etl/?$", "/health");
        var fabrica = new JdkClientHttpRequestFactory(HttpClient.newBuilder()
                .connectTimeout(Duration.ofSeconds(5)) // Python desligado: desiste em 5 s.
                .build());
        fabrica.setReadTimeout(Duration.ofMinutes(5)); // Gravar 20 mil linhas no Neon pode demorar.
        this.http = RestClient.builder().requestFactory(fabrica).build();
    }

    /**
     * Acorda o Python sem esperar a resposta. No Render gratuito ele "dorme" depois de 15 min parado
     * e leva quase 1 minuto para ligar. Chamado no login e ao abrir uma planilha, para ele já estar
     * acordado quando a pessoa clicar em Liberar.
     */
    public void acordar() {
        CompletableFuture.runAsync(() -> {
            try {
                http.get().uri(urlSaude).retrieve().toBodilessEntity();
            } catch (Exception e) {
                log.warn("Não deu para acordar o Python em {}: {}", urlSaude, e.getMessage());
            }
        });
    }

    /** Envia a carga ao Python e devolve a resposta dele (ex.: { "loteId": 12, "clientesGravados": 5 }). */
    public Map<String, Object> enviar(Map<String, Object> pedido) {
        try {
            RestClient.RequestBodySpec requisicao = http.post()
                    .uri(url)
                    .contentType(MediaType.APPLICATION_JSON);
            if (!chave.isBlank()) requisicao.header("X-ETL-Key", chave); // Só o nosso Java consegue gravar pelo Python.

            Map<String, Object> resposta = requisicao.body(pedido)
                    .retrieve()                                  // Resposta 4xx/5xx vira RestClientResponseException.
                    .body(new ParameterizedTypeReference<>() {});
            return resposta == null ? Map.of() : resposta;

        } catch (RestClientResponseException e) { // O Python respondeu, mas com erro -> 502.
            log.error("Python respondeu {}: {}", e.getStatusCode().value(), e.getResponseBodyAsString());
            if (e.getStatusCode().value() == 401) { // O Python recusou a chave: a ETL_CHAVE dos dois serviços está diferente.
                throw new RegraDeNegocioException(HttpStatus.BAD_GATEWAY,
                        "Os clientes não foram gravados: a chave ETL_CHAVE do Java e a do Python estão diferentes. "
                        + "No Render, coloque o mesmo valor nos dois serviços (sem espaços) e tente de novo.");
            }
            throw new RegraDeNegocioException(HttpStatus.BAD_GATEWAY,
                    "O serviço de análise não conseguiu gravar os clientes (erro " + e.getStatusCode().value() + "). Tente de novo.");
        } catch (ResourceAccessException e) {     // Não deu para falar com o Python (desligado) -> 503.
            log.error("Python fora do ar em {}: {}", url, e.getMessage());
            throw new RegraDeNegocioException(HttpStatus.SERVICE_UNAVAILABLE,
                    "O serviço de análise está desligado. Ligue o Python (python -m uvicorn api:app --port 8000) e tente de novo.");
        }
    }
}
