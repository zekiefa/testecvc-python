 # PRD — Protótipo visual de reservas (Agência e Usuário)
 
 **Repositório:** testecvc-python  
 **Maturidade do artefato:** Implementado (v1) — aguardando teste de usabilidade  
 **Cobertura:** discussão de produto, evidência do contrato v1/v2 (testecvc-quarkus), estado do repositório Flask, dimensões selecionadas  
 **Lacunas conhecidas:** API/Broker/Postgres precisam subir na máquina do testador (ver README de cada repo); o v1/JWT foi descontinuado — o protótipo usa o contrato v2 (`X-Api-Key`)  
 **Modelo de colaboração:** Conselho dinâmico (produto = Lead PM)  
 **Handoff pretendido:** agente de implementação / engenharia  
 **Idioma:** português (pt-BR)
 
 ---
 
 ## 1. Resumo da decisão de produto
 
 **Definição do produto em uma frase:** Um protótipo web Flask com duas visões separadas e navegáveis — Agência (administração de reservas) e Usuário (jornada de reserva do hóspede) — consumindo as APIs reais do backend Quarkus (contratos v1 e v2) com banco PostgreSQL real em Docker, sem dados mockados.
 
 **Usuário principal:** atendente de agência de viagens e hóspede final.
 
 **Situação atual (superada):** ~~esqueleto Flask com rotas stub~~. O protótipo está implementado: `app.py` + `client.py`, 21 testes, duas visões contra API + broker + Postgres reais. O fluxo de reserva (catálogo → hold → confirm → reserva no domínio) funciona de ponta a ponta.
 
 **Alternativa atual:** testar a API Quarkus apenas via `curl` sem interface visual.
 
 **Promessa do produto:** permitir que duas pessoas testem de fato os fluxos de reserva — uma no papel de agência, outra no papel de hóspede — contra um backend real (API + Broker + banco Docker), validando usabilidade e regras de negócio.
 
 **Mecanismo decisivo:** Flask consome endpoints REST do Quarkus (v1 para usuário, v2 para agência), exibe HTML/templates Jinja2, repassa erros RFC 7807 e respeita a taxa de 11,76% e o grafo de estados da reserva.
 
 **Sinal primário de sucesso:** duas pessoas conseguem completar, sem ajuda do desenvolvedor, o fluxo de reserva (usuário) e o fluxo de hold/confirmação/cancelamento (agência) no protótipo rodando localmente.
 
 **Guardrails:** sem pagamento real, sem reembolso financeiro efetivo, sem e-mail, sem multi-tenant produtivo, sem dados mockados.
 
 ---
 
 ## 2. Fronteira negativa
 
 ### Não deve
 - Não usar dados mockados de catálogo, tarifas ou estoque — tudo deve vir do Broker + API Quarkus reais.
 - Não incluir processamento de pagamento real.
 - Não incluir reembolso financeiro efetivo (apenas exibição simulada do valor de reembolso na UI).
 - Não incluir notificação por e-mail.
 - Não incluir multi-moeda.
 - Não incluir multi-tenant produtivo com isolamento completo.
 - Não incluir cadastro de novos usuários (login apenas com credenciais fixas de desenvolvimento).
 - Não integrar com broker externo diferente do testecvc-broker-quarkus.
 
 ### Não agora
 - Rate limiting produtivo.
 - Agente de IA.
 - Check-out físico / integração com PMS.
 
 ### Restrições rígidas
 - Taxa de serviço fixa de 11,76% (1176 bps) sobre tarifa líquida de atacado, por adulto e criança, por noite (DEC-0002).
 - Estados da reserva: CONFIRMED → CHECKED_IN → CHECKED_OUT; CONFIRMED → CANCELLED; CONFIRMED → NO_SHOW. Transições inválidas → 409.
 - CANCELLED devolve estoque; NO_SHOW não devolve.
 - Reserva de terceiro responde 404, nunca 403.
 - Erros no formato RFC 7807 (`type`, `status`, `detail`, `traceId`).
 - Idempotência: mesma `Idempotency-Key` do mesmo dono → 200 com reserva original; chave de outro dono → 409.
 
 ### Qualidades protegidas
 - Fidelidade aos contratos v1/v2 do Quarkus (nomes de endpoints, campos, estados, códigos de erro).
 - Duas visões claramente separadas por papel (Agência vs Usuário).
 - Backend real (não mockado): API na 8080, Broker na 8081, PostgreSQL via Docker.
 
 ---
 
 ## 3. Evidência, suposições e validação
 
 | Afirmação | Tipo | Confiança | Status de validação |
 |---|---|---|---|
 | API Quarkus expõe contratos v1 e v2 conforme `openapi/service-v2.yaml` | Fato | Alta | Confirmado (repo testecvc-quarkus) |
 | testecvc-python tem esqueleto Flask com blueprints `hotel` e `booking` | Fato | Alta | Confirmado (repo testecvc-python) |
 | Rotas atuais do Flask são stubs (retornam `0`) | Fato | Alta | Confirmado (repo testecvc-python) |
 | Taxa de 11,76% é a decisão de produto vigente (DEC-0002) | Fato | Alta | Confirmado (.super-pm/decisions.pt-BR.md) |
 | Ambiente Docker disponível para API + Broker + PostgreSQL | Suposição do usuário | Média | Pendente (validar no ambiente do testador) |
 | Chaves RSA JWT do Quarkus podem ser geradas com `generate_jwtkeys.sh` | Fato | Alta | Confirmado (README testecvc-quarkus) |
 | Login simulado (usuario/senha) é suficiente para teste de usabilidade | Suposição | Média | Pendente |
 
 ### Suposição de maior impacto
 **Hipótese:** Um protótipo Flask consumindo API + Broker reais em Docker é suficiente para dois testadores validarem usabilidade dos fluxos de agência e usuário sem necessidade de backend mockado.
 
 **Comportamento previsto:** Ambos os fluxos (usuário e agência) completam end-to-end no protótipo, com preços, estados e erros vindos do backend real.
 
 **Método e amostra:** Teste de usabilidade com 2 pessoas (1 agência, 1 usuário), observando conclusão dos fluxos críticos.
 
 **Limite de decisão:** Se alguma pessoa não conseguir completar o fluxo sem ajuda do desenvolvedor, o protótipo precisa de ajuste de UI/UX.
 
 **Resultado observado:** Pendente.
 
 **Interpretação:** Pendente.
 
 **Decisão alterada ou mantida:** Pendente.
 
 ---
 
 ## 4. Dimensões de produto selecionadas
 
 ### Demanda e valor
 - Participantes: agência de viagens (atendente) e hóspede final.
 - Situação: testar produto de reservas antes de uma eventual versão de produção.
 - Necessidade: interface visual para validar fluxos de reserva sem depender de `curl`.
 - Alternativa: chamar a API Quarkus diretamente via terminal.
 - Troca de valor: usabilidade validada cedo, antes de investir em frontend de produção.
 - Objetivo: protótipo funcional para teste de usabilidade interno.
 
 ### Sistema do produto
 - Mecanismo: Flask consome REST do Quarkus (v1 usuário, v2 agência).
 - Fronteira do sistema: frontend Flask ↔ API Quarkus (8080) ↔ Broker Quarkus (8081) ↔ PostgreSQL (Docker).
 - Componentes: rotas Flask, templates Jinja2/HTML, cliente HTTP para chamar APIs.
 - Regras: taxa 11,76%, grafo de estados, idempotência, anti-overbooking, RFC 7807.
 - Economia: não se aplica (protótipo).
 - Escopo: duas visões, check-in/check-out incluídos, sem pagamento/e-mail/multi-tenant.
 
 ### Uso e entrega
 - Ciclo de uso: login → busca → escolha → reserva → consulta → cancelamento (usuário); login agência → busca → cotação → hold → confirma → listagem → cancelamento → fatura (agência).
 - Operação: rodar `flask run` em localhost:8080 com API e Broker subidos.
 - Propriedade: produto (este PRD), implementação (agente/engenharia).
 - Cumprimento: contratos v1/v2 do Quarkus.
 - Suporte: não se aplica (protótipo).
 - Recuperação: reiniciar containers Docker se necessário.
 
 ### Pontos de contato e forma
 - Interface: web, navegador desktop.
 - Dispositivo: navegador em localhost:8080.
 - Forma: aplicação web monopágina ou multi-página com templates Jinja2.
 - Canal: HTTP local.
 - Ambiente: Docker (API + Broker + PostgreSQL) + Flask local.
 
 ### Experiência e confiança
 - Caráter do produto: utilitário de teste, não de produção.
 - Compreensão: telas claras, separados por papel, preço visível com taxa 11,76%.
 - Feedback: mensagens de erro RFC 7807 repassadas do backend.
 - Sinais de qualidade: estados da reserva visíveis, preço congelado na reserva.
 - Acessibilidade: não se aplica (protótipo).
 - Segurança: autenticação X-Api-Key (agência) e JWT (usuário), sem dados sensíveis reais.
 
 ---
 
 ## 5. Módulos — Software (aplicável)
 
 ### Jornada, estado, permissões, exceções, falha e recuperação
 - Jornada Agência: bootstrap/tenant → busca → cotação → hold → confirma → listagem → cancelamento → fatura.
 - Jornada Usuário: login → busca → detalhe hotel (quartos/regimes) → reserva → consulta → cancelamento → check-in → check-out.
 - Permissões: agência autenticada por `X-Api-Key`; usuário autenticado por `Authorization: Bearer <token>`.
 - Exceções: 409 (sem estoque, transição inválida), 404 (não encontrado / reserva de terceiro), 503 (broker fora / cotação incompleta).
 - Falha e recuperação: erro de conexão com API/Broker → mensagem amigável ao usuário; reiniciar containers Docker.
 
 ### Contrato de dados, confiabilidade, avaliação, fallback e supervisão humana
 - Contrato de dados: seguir `openapi/service-v2.yaml` (v2) e endpoints v1 do Quarkus (`openapi` ou `docs/ai/capabilities.md`).
 - Confiabilidade: backend real, não mockado; se API ou Broker estiverem fora, exibir erro claro.
 - Avaliação: teste de usabilidade com 2 pessoas.
 - Fallback: não se aplica (protótipo contra backend real).
 - Supervisão humana: o desenvolvedor acompanha o primeiro teste.
 
 ### Integrações, limites de plataforma, migração e compatibilidade
 - Integrações: Flask → HTTP REST → Quarkus API (8080) e Broker (8081).
 - Limites de plataforma: período máximo 30 noites; adults ≥ 1; children 0–10.
 - Migração: não se aplica (protótipo).
 - Compatibilidade: Flask + Python 3.10; consumir JSON do Quarkus.
 
 ---
 
 ## 6. Escopo detalhado
 
 ### Dentro do escopo (obrigatório)
 
 **Visão Agência (contrato v2):**
 1. Login/bootstrap de agência com `X-Api-Key` (criar tenant e exibir API key).
 2. Buscar hotéis por cidade, check-in, check-out, adultos, crianças.
 3. Cotação com snapshot (total com taxa 11,76%, válida por tempo limitado).
 4. Criar hold (bloqueio de allotment por noite com TTL).
 5. Confirmar hold → gera reserva firme.
 6. Listar reservas da agência (filtro por status e data).
 7. Cancelar reserva (reembolso proporcional da comissão, CDC art. 49 — exibição simulada).
 8. Consultar faturas mensais (OPEN / PAID / OVERDUE / CANCELLED).
 
 **Visão Usuário (contrato v1):**
 1. Login com credenciais de desenvolvimento (`usuario` / `senha`).
 2. Buscar hotéis por cidade, datas, pax.
 3. Detalhe do hotel com quartos e regimes cotados (disponível / indisponível).
 4. Escolher quarto e regime → criar reserva idempotente.
 5. Consultar própria reserva (dados, preço congelado, status).
 6. Cancelar própria reserva (devolve estoque).
 7. Check-in (a partir da data de entrada).
 8. Check-out (exige CHECKED_IN).
 
 **Backend real:**
 - API Quarkus na porta 8080.
 - Broker Quarkus na porta 8081.
 - PostgreSQL via Docker / Dev Services.
 - Sem dados mockados de catálogo, tarifas ou estoque.
 
 ### Fora do escopo (não faremos)
 - Pagamento real / processamento de cartão.
 - Reembolso financeiro efetivo.
 - Notificação por e-mail.
 - Multi-moeda.
 - Multi-tenant produtivo.
 - Cadastro de novos usuários.
 - Integração com broker externo diferente do testecvc-broker-quarkus.
 - Rate limiting produtivo.
 - Agente de IA.
 
 ---
 
 ## 7. Critérios de aceitação
 
 1. Duas visões separadas e navegáveis (Agência / Usuário) com mudança de contexto clara.
 2. Fluxo Agência end-to-end com backend real: login → busca → cotação → hold → confirmação → listagem → cancelamento → fatura.
 3. Fluxo Usuário end-to-end com backend real: login → busca → escolha de quarto/regime → reserva → consulta → cancelamento → check-in → check-out.
 4. Preço exibido inclui taxa de 11,76% e total coerente (diária × noites × pax).
 5. Estados da reserva respeitam o grafo do Quarkus; transições inválidas bloqueadas com 409.
 6. Protótipo roda com API + Broker + banco Docker subindo de verdade, sem dados mockados.
 7. Endpoints da API Quarkus consumidos conforme contrato v1/v2 (`openapi/service-v2.yaml`).
 8. Erros RFC 7807 (`type`, `status`, `detail`, `traceId`) exibidos na UI quando ocorrem.
 
 ---
 
 ## 8. Métricas
 
 - Taxa de conclusão do fluxo de reserva (usuário).
 - Taxa de conclusão do fluxo de hold/confirmação (agência).
 - Número de reservas criadas com sucesso no protótipo.
 - Erros 409/503 ocorridos durante testes de usabilidade.
 
 ---
 
 ## 9. Riscos
 
 | Risco | Probabilidade | Impacto | Mitigação |
 |---|---|---|---|
 | Broker ou API Quarkus não subirem no Docker do testador | Média | Alto | Verificar `docker-compose` / scripts de subida antes do teste |
 | Contrato v1/v2 desatualizado ou indisponível | Baixa | Alto | Consultar `openapi/service-v2.yaml` e `docs/ai/capabilities.md` no repo testecvc-quarkus |
 | Autenticação JWT exigir chaves RSA (`generate_jwtkeys.sh`) | Média | Médio | Gerar chaves antes de iniciar o protótipo |
 | CORS entre Flask (8080) e API Quarkus (8080) | Média | Médio | Configurar CORS no Flask ou usar proxy |
 
 ---
 
 ## 10. Próximos passos
 
 1. Validar que API + Broker + PostgreSQL sobem no Docker do ambiente de teste.
 2. Gerar chaves JWT (`./generate_jwtkeys.sh` no repo testecvc-quarkus).
 3. Implementar rotas Flask para as duas visões consumindo as APIs reais.
 4. Criar templates Jinja2/HTML para as telas de agência e usuário.
 5. Executar teste de usabilidade com 2 pessoas (1 agência, 1 usuário).
 6. Ajustar UI/UX com base nos resultados.
 
 ---
 
 
---

## 11. Roteiros de teste de usabilidade

**Objetivo:** verificar se duas pessoas concluem os fluxos sem ajuda do desenvolvedor —
o sinal primário de sucesso da §1.

**Ambiente:** `http://localhost:5000` (API 8080 + broker 8081 + Postgres de pé).
Ver [`README.md`](README.md) para subir.

**Dados fixos de teste** (o seed do broker só tem Serra Negra):

| Campo | Valor |
|---|---|
| Cidade | `serra-negra` |
| Check-in / check-out | `2027-04-10` → `2027-04-13` (3 noites) |
| Adultos / crianças | `1` / `0` |

> Use **datas futuras e períodos diferentes entre testadores**. O estoque do broker é real:
> um hold confirmado consome allotment e a segunda tentativa no mesmo período devolve 409.

### 11.1 Roteiro A — Usuário (hóspede)

**Papel:** hóspede. **Tempo esperado:** 4–6 min. **Sem instrução prévia além de "reserve uma estadia".**

| # | Passo | O que o testador deve fazer | Observar |
|---|---|---|---|
| A1 | Chegar | Abrir a home e escolher **Usuário** | Encontra a visão sem ajuda? |
| A2 | Buscar | Preencher cidade e datas, buscar | Entende que cidade é texto e data é ISO? |
| A3 | Escolher | Abrir o detalhe de um hotel | Vê quartos e preços com clareza? |
| A4 | Cotar | Clicar em "cotar" e ler o total | Entende o que compõe o preço? |
| A5 | Reservar | Confirmar a reserva | Consegue concluir? Recebe erro? Qual? |
| A6 | Ver resultado | Conferir se a reserva aparece | Sabe onde procurar? |

**Perguntas ao final (não durante):**
1. O que você achou que ia acontecer ao clicar em "Reservar"?
2. O preço mostrado bateu com o que você esperava pagar? Faltou alguma informação (taxa, impostos)?
3. Em que momento você ficou em dúvida sobre o que fazer?
4. Você confiaria nessa reserva? Por quê?

### 11.2 Roteiro B — Agência

**Papel:** atendente de agência. **Tempo esperado:** 6–10 min.

| # | Passo | O que o testador deve fazer | Observar |
|---|---|---|---|
| B1 | Entrar | Abrir **Agência** e criar a agência (obter API key) | Entende o conceito de API key? Acha que é "login"? |
| B2 | Buscar | Buscar hotéis no período | Chega ao mesmo resultado do usuário? |
| B3 | Alocar | Criar um hold e confirmar | Entende a diferença entre hold e reserva? |
| B4 | Listar | Ver as reservas da agência | Aparece preço, comissão e status? |
| B5 | Cancelar | Cancelar uma reserva | Vê o valor de reembolso? Acha o 409 compreensível? |
| B6 | Faturar | Abrir as faturas do mês | Entende que a fatura é da agência, não do hóspede? |

**Perguntas ao final:**
1. A diferença entre **hold** e **reserva** ficou clara? Onde ela deveria aparecer na tela?
2. O que é "comissão" para você? O número exibido faz sentido?
3. Ao cancelar, o valor devolvido foi o que você esperava?
4. O que faltou para você operar isso o dia inteiro?

### 11.3 Protocolo de observação

- **Não ajudar** durante a tarefa. Se o testador travar, anote o ponto e o tempo (não intervenha).
- **Registrar:** passo onde travou, tempo por passo, mensagem de erro exibida, o que ele disse em voz alta.
- **Erros do backend são achado, não falha do teste:** 409 (estoque), 401 (API key), 503 (broker fora) — anote o `traceId` exibido na UI; ele permite achar o log.
- **Falha de usabilidade** = testador não conclui o passo **sem ajuda**.
- **Falha de produto** = testador conclui, mas entende errado o que aconteceu (ex.: acha que pagou).

### 11.4 Critérios de aprovação

| Critério | Meta |
|---|---|
| Conclusão do fluxo Usuário (A1–A6) sem ajuda | 2 de 2 testadores |
| Conclusão do fluxo Agência (B1–B6) sem ajuda | 2 de 2 testadores |
| Erro de backend não tratado na UI (stack trace / 500 cru) | **zero** |
| Testador confunde hold com reserva confirmada | no máximo 1 |
| Tempo até a primeira reserva | ≤ 10 min |

**Se qualquer critério falhar:** registrar o achado como tarefa no Beads (`bd create`), ligado a
este PRD, e **não** ajustar a UI durante a sessão — a rodada seguinte valida a correção.

### 11.5 O que este teste **não** prova

- Escala, concorrência e carga (o protótipo é single-user).
- Pagamento e reembolso financeiro (fora do escopo, §2).
- Multi-tenant produtivo (o isolamento por API key é funcional, não auditado).
- Acessibilidade e responsividade (não implementadas).

---

*Este PRD é um rascunho de produto, não prova de implementação. Não converte suposições em fatos. Qualquer mudança de direção (ex.: adicionar pagamento, mockar dados, remover check-in/check-out) deve ser registrada como nova decisão de produto.*
