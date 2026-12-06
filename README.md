# Prova Back-end ERP + IA — Felipe de Almeida Gomes

API de **Produtos e Estoque** de um ERP, feita com FastAPI, PostgreSQL, Redis e worker
assíncrono. Inclui autenticação JWT, CRUD com validação, paginação e filtros, cache Redis
e processamento em background com `arq`.

**Stack:** Python 3.12 · FastAPI · Pydantic v2 · SQLAlchemy 2 (async) · asyncpg · Alembic ·
PostgreSQL 16 · Redis 7 · arq · Docker Compose

---

## Comece aqui (5 minutos)

Pré-requisito: **Docker + Docker Compose**. Não é necessário instalar Python, PostgreSQL
ou Redis no host.

```bash
cp .env.example .env
docker compose up --build -d
```

O compose sobe `api`, `worker`, `postgres` e `redis`. A API aplica as migrations do
Alembic e roda o seed automaticamente antes de iniciar o Uvicorn.

| Endereço | O que é |
|---|---|
| http://localhost:8000/docs | Swagger |
| http://localhost:8000/health | liveness |
| http://localhost:8000/health/ready | readiness (Postgres + Redis) |

Credenciais do seed:

| Email | Senha |
|---|---|
| `admin@erp.com` | `admin123` |
| `teste@erp.com` | `teste123` |

O seed também cria 5 produtos com estoques diferentes, úteis para testar filtros e o
alerta do worker.

> Estas credenciais são **apenas para desenvolvimento local**. Troque `JWT_SECRET` e as
> senhas antes de qualquer uso real; o seed não deve ser usado em produção.

### Verificar se subiu

```bash
docker compose ps
curl http://localhost:8000/health
docker compose logs -f api worker
```

Para derrubar:

```bash
docker compose down       # preserva os dados
docker compose down -v    # apaga os volumes
```

---

## O que está implementado

O PDF tem 7 partes e 11 questões — a numeração pula a Questão 5.

| Parte | Questão | Tema | Status |
|---|---|---|---|
| 1 | Q1 | Arquitetura de microsserviços | ✅ Documentada |
| 1 | Q2 | Estrutura de camadas | ✅ Documentada |
| 2 | Q3 | asyncio × threading × multiprocessing | ✅ Documentada |
| 2 | Q4 | Consulta paralela com timeout e retry | ✅ Implementado |
| 3 | Q6 | CRUD, JWT, filtros, cache e worker | ✅ Implementado |
| 4 | Q7 | Docker e orquestração | ✅ Implementado |
| 5 | Q8 | Agente determinístico sem LLM | ✅ Implementado |
| 5 | Q9 | LLM, function calling, MCP e guardrails | ✅ Documentada |
| 6 | Q10 | Perfil e avaliação de Go | ✅ Documentada |
| 7 | Q11 | Portfólio | ✅ Preenchida |

---

## Estrutura

```
app/
  main.py                  # app FastAPI + lifespan (Redis, arq, engine)
  core/
    config.py              # Settings
    security.py            # argon2 + JWT
    cache.py               # cache genérico (get/set/delete)
    queue.py               # RedisSettings compartilhado
  api/
    deps.py                # get_current_user, get_redis, get_arq
    v1/
      router.py
      endpoints/
        agregacao.py
        agente.py
        auth.py
        health.py
        produtos.py
  agente/
    parser.py              # interpretação da Q8
  integrations/
    mock_services.py       # fontes simuladas da Q4
    resiliencia.py         # timeout + retry
  db/
    base.py
    session.py             # engine + SessionFactory
    models/                # Produto, Usuario
    repositories/          # ProdutoRepository, UsuarioRepository
  worker/
    settings.py            # WorkerSettings
    tasks/estoque.py       # alerta de estoque baixo
alembic/
scripts/seed.py
tests/
```

Camadas: **router → schema → repository → model**. O router cuida de HTTP, o schema do
contrato, o repository do SQL e o model da tabela. O worker reutiliza os models e a sessão,
mas não usa `Depends`/`Request`.

---

## Endpoints

Todas as rotas de `/produtos` e `/agente` exigem `Authorization: Bearer <token>`.
`/agregacao` é pública.

| Método | Rota | Descrição |
|---|---|---|
| POST | `/auth/token` | login, devolve o JWT |
| GET | `/produtos` | listagem com paginação e filtros |
| POST | `/produtos` | cria produto |
| GET | `/produtos/{id}` | busca por id (com cache) |
| PATCH | `/produtos/{id}` | atualização parcial |
| DELETE | `/produtos/{id}` | remove produto |
| GET | `/agregacao/produtos/{id}/visao` | agregação paralela com timeout e retry (Q4) |
| POST | `/agente/perguntar` | agente determinístico (Q8) |
| GET | `/health` | liveness |
| GET | `/health/live` | liveness alternativo |
| GET | `/health/ready` | readiness (Postgres + Redis) |

### Filtros e paginação

`GET /produtos?pagina=1&tamanho=10&nome=&preco_min=&preco_max=&estoque_min=&estoque_max=`

- `pagina >= 1`, `tamanho` entre 1 e 100;
- `nome` é busca parcial, case-insensitive;
- `preco_min > preco_max` ou `estoque_min > estoque_max` retorna **422**;
- resposta: `{itens, total, pagina, tamanho}`.

### Exemplo com curl

```bash
TOKEN=$(curl -s -X POST http://localhost:8000/auth/token \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@erp.com","senha":"admin123"}' \
  | python3 -c "import sys, json; print(json.load(sys.stdin)['access_token'])")

curl -H "Authorization: Bearer $TOKEN" "http://localhost:8000/produtos?tamanho=5"

curl -X POST http://localhost:8000/produtos \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"nome":"Monitor 24","preco":"699.00","quantidade_em_estoque":3}'
```

---

## Testes

São **34 testes**, todos rodando **sem Docker**, usando SQLite em memória, `fakeredis` e um
`FakeArq`.

```bash
uv sync
make check
```

| Comando | O que faz |
|---|---|
| `make lint` | ruff |
| `make typecheck` | pyright |
| `make test` | pytest |
| `make check` | lint + typecheck + test |

Cobrem: health, token válido/inválido, login (200/401), proteção das rotas, CRUD,
paginação, filtros, validação de faixa, enfileiramento no POST/PATCH, agregação com falha
parcial e o agente determinístico.

O cache Redis e o processamento real do job pelo worker são validados manualmente em
Docker (veja abaixo).

---

## Cache Redis

- Aplicado em `GET /produtos/{id}`, chave `api:produtos:{id}`, TTL `CACHE_TTL_SECONDS`.
- **Invalidação por exclusão** da chave no `PATCH` e no `DELETE`, **depois do commit**.
- Falha do Redis degrada para o banco (`try/except RedisError`), sem derrubar a request.

## Worker (arq)

- Tarefa `verificar_estoque_baixo(produto_id)`.
- Enfileirada no `POST` e no `PATCH` (quando o estoque muda), depois da persistência.
- O worker relê o produto do banco e loga um alerta se
  `quantidade_em_estoque <= LOW_STOCK_THRESHOLD`.
- Serviço `worker` no compose, com healthcheck via `arq ... --check`.
- Logs: `docker compose logs -f worker`.

Teste manual do worker:

```bash
# crie um produto com estoque baixo pela API
# depois acompanhe:
docker compose logs -f worker
# esperado: "Estoque baixo: <nome> (X unidades)"
```

---

## Decisões técnicas

- **SQLAlchemy 2 async + asyncpg:** tipagem com `Mapped`, pool assíncrono, integração com
  Alembic e possibilidade de descer para SQL puro quando necessário.
- **Alembic:** schema versionado; `docker compose up` aplica as migrations automaticamente.
- **Validação em duas camadas:** Pydantic na borda e `CHECK` no banco para preço e estoque.
- **JWT HS256 + argon2 (`pwdlib`):** `sub` com o email, expiração de 30 minutos.
- **Cache com invalidação por `DELETE`:** evita sobrescrever valor novo com valor
  antigo; o TTL é rede de segurança.
- **arq em vez de Celery:** async nativo e usa o mesmo ecossistema Redis da aplicação.
- **Testes:** sem depender de Postgres/Redis/Docker.

---

## Limitações conhecidas

- Alertas de estoque baixo são apenas logados, não persistidos em tabela.
- Não há deduplicação de alertas; cada execução pode logar novamente.
- Não há autorização por papel: todo usuário autenticado pode escrever.
- `DELETE` é físico.

---

## O que ficou de fora / com mais tempo

- autorização por papel (hoje todo usuário autenticado escreve);
- alerta persistido em tabela, não só log;
- deduplicação de alertas;
- exclusão lógica no lugar da física;
- histórico de movimentação de estoque;
- idempotência nas escritas;
- cache da listagem com invalidação por versão;
- rate limiting;
- métricas Prometheus e tracing OpenTelemetry;
- testes de integração com Postgres/Redis reais e execução real do worker;
- CI;
- refresh token / revogação de JWT.

---

## Parte 1 — Arquitetura

### Q1 — Microsserviços de ERP

Eu manteria **Pedidos e Estoque no mesmo serviço**. Reservar estoque faz parte de confirmar
o pedido: ou os dois acontecem, ou nenhum. Juntos, isso é uma transação local no
PostgreSQL; separados, vira uma saga com compensação, mais código e um estado
intermediário estranho (pedido confirmado sem estoque reservado).

**Clientes** e **Financeiro** continuam como serviços separados, cada um com seu banco.
Banco compartilhado entre serviços transforma qualquer `ALTER TABLE` em negociação entre
times.

**Comunicação:**

- **REST síncrono** quando a resposta bloqueia a decisão (ex.: consultar limite de crédito
  antes de aceitar um pedido). O custo é depender do outro serviço estar de pé.
- **Eventos assíncronos** para efeitos que podem acontecer depois (ex.: `PedidoConfirmado`
  para o Financeiro emitir o título).

**PostgreSQL e Redis:**

- PostgreSQL é a fonte da verdade, com transação e constraints. Reserva de estoque exige
  consistência.
- Redis fica com cache, fila (`arq`), rate limit e chaves de idempotência.
- Pub/sub do Redis não guarda mensagem; se ninguém estiver ouvindo, ela some. Para fila
  durável, usar uma fila com persistência.

**API Gateway:** autenticação, rate limit, roteamento, TLS e geração de `trace_id`. Não
colocaria regra de negócio nele.

**Observabilidade:** logs estruturados em JSON com o mesmo `trace_id`, métricas com
Prometheus/Grafana e tracing com OpenTelemetry. As prioridades seriam:

1. erro e latência dos fluxos que param a empresa (confirmar pedido, reservar estoque);
3. saúde do banco;
4. alerta de negócio: pedidos confirmados sem título emitido há mais de X minutos.

### Q2 — Estrutura de camadas no FastAPI

Para um serviço de médio/grande porte, eu usaria:

```
app/
  core/          # config, segurança, conexão, dependências
  api/           # routers e dependências HTTP
  schemas/       # contratos Pydantic de entrada e saída
  services/      # regra de negócio e transações
  repositories/  # acesso a dados
  models/        # mapeamento ORM
  workers/       # tarefas de fila
tests/
```

| Camada | Responsabilidade | Por que existe |
|---|---|---|
| **routers** | HTTP: status, dependências, entrada/saída | mantém o framework isolado |
| **schemas** | contrato Pydantic | validação e documentação sem expor o ORM |
| **services** | regra de negócio e transação | testável sem FastAPI; reutilizável por worker |
| **repositories** | SQL/acesso a dados | único lugar que conhece o ORM |
| **models** | tabelas | mapeamento do banco |
| **core** | config, segurança, sessão | infraestrutura comum |
| **workers** | tarefas assíncronas | reutiliza services sem depender de HTTP |

O ganho principal é **testabilidade**: service e repository não importam FastAPI. Dá para
testar regra de negócio sem subir servidor e trocar o banco por um fake. Erro de negócio
vira HTTP em um lugar só (no router ou em um handler).

Sempre devolvo um schema, mesmo que tenha a mesma assinatura do model. Assim o contrato
da API não fica preso à tabela: mudar uma coluna ou criar um campo interno não vaza para
a resposta.

**Princípios:** SOLID, principalmente responsabilidade única e inversão de dependência;
Clean Architecture na ideia da dependência apontar para dentro, sem a estrutura completa;
DDD leve, separando por domínio sem excesso de abstração.

**Neste projeto**, o tamanho não justificou a camada de service. Ficou **router →
repository → model**, com schemas junto do endpoint. A regra de negócio simples
(validação, enqueue, cache) está no router; o SQL está no repository. Se o projeto
crescer, o primeiro passo seria extrair um `ProdutoService`, porque hoje o worker e a API
compartilham models/sessão, mas não uma camada de regra.

---

## Parte 2 — Assíncrono e concorrência

### Q3 — asyncio, threading e multiprocessing

A pergunta que separa os três é: **o que está travando? Espera, bloqueio ou conta?**

**asyncio — espera de I/O**

Um único event loop alterna entre tarefas nos pontos de `await`. Não há execução paralela
de, mas enquanto uma tarefa espera o banco ou a rede, outra avança. É barato e
depende de todo mundo cooperar: uma chamada bloqueante congela o loop e todas as
requisições do processo.

No ERP, é o caso da consulta a três serviços externos ao mesmo tempo. Em vez de 300 + 300
+ 300 ms sequenciais, o `asyncio.gather` faz as três em paralelo e a resposta leva ~300
ms. Também é o modelo natural do FastAPI e do worker `arq`.

**threading — bloqueio de I/O sem versão async**

Threads de verdade, mas o GIL impede duas threads de executarem Python ao mesmo tempo.
Ainda assim, ajudam quando a biblioteca é síncrona e passa a maior parte do tempo
esperando I/O.

No ERP: importar um CSV grande com pandas, baixar um arquivo do S3 com cliente síncrono ou
usar um SDK legado. Rodar isso em uma thread separada mantém a API respondendo.

**multiprocessing — conta de CPU**

Processos separados, cada um com seu interpretador e sua memória. É a única forma de usar
vários núcleos com Python puro. O custo é alto: serialização de dados, memória duplicada e
startup.

No ERP: fechamento do mês gerando milhares de PDFs, cálculo pesado de previsão de demanda
ou processamento de imagens.

**Resumo:**

| Cenário | Ferramenta |
|---|---|
| Várias chamadas de rede/banco independentes | asyncio |
| Biblioteca síncrona bloqueante | threading / `to_thread` |
| CPU pesada em Python puro | multiprocessing |
| Muitos jobs pesados e isolados | fila + multiprocessing |


### Q4 — Consulta paralela com timeout e retry

Endpoint implementado: `GET /agregacao/produtos/{produto_id}/visao`.

Ele consulta três fontes simuladas — `estoque-service`, `financeiro-service` e
`cliente-service` — com latências diferentes. As três rodam ao mesmo tempo com
`asyncio.gather`.

Cada fonte executa dentro do helper `com_resiliencia` (`app/integrations/resiliencia.py`),
que:

- aplica timeout individual de 1,5s por tentativa (`asyncio.timeout`);
- faz até 2 tentativas, com backoff de 0,2s;
- repete apenas em `TimeoutError`/`ConnectionError`;
- nunca levanta exceção: devolve `{ok: true, dados}` ou `{ok: false, erro}`.

Por isso uma fonte fora do ar não derruba a resposta. O endpoint devolve **200** mesmo com
falha parcial:

```json
{
  "produto_id": 1,
  "completo": false,
  "fontes": {
    "estoque": {"ok": true, "dados": {"quantidade_em_estoque": 12}},
    "financeiro": {"ok": false, "erro": "timeout"},
    "cliente": {"ok": true, "dados": {"nome": "Cliente Exemplo"}}
  }
}
```

Para testar manualmente, o query param `simular_falha` derruba fontes específicas:

```http
GET /agregacao/produtos/1/visao?simular_falha=financeiro
GET /agregacao/produtos/1/visao?simular_falha=estoque,financeiro,cliente
```

Código: `app/integrations/mock_services.py`, `app/integrations/resiliencia.py` e
`app/api/v1/endpoints/agregacao.py`. Testes em `tests/test_agregacao.py` e
`tests/test_resiliencia.py`.

**Limitação:** as integrações são mocks. O endpoint demonstra concorrência, timeout, retry
e degradação parcial, mas não consulta serviços reais nem cria pedidos.

---

## Parte 3 — API RESTful (Q6)

Implementação detalhada nas seções **Endpoints**, **Cache Redis** e **Worker** acima.

**ORM e driver:** SQLAlchemy 2 em modo async com asyncpg. A escolha foi por tipagem com
`Mapped`, integração com Alembic, pool assíncrono e possibilidade de descer para SQL puro
quando necessário. O driver puro (`asyncpg` direto) seria mais rápido em consultas
simples, mas exigiria reimplementar mapeamento e migrations à mão.

**Validação em duas camadas:** Pydantic recusa preço/estoque negativos, nome vazio ou
numérico. As mesmas regras existem como `CHECK` no banco. A validação de aplicação protege
a API; a constraint protege o dado de scripts e cargas manuais. Preço usa `Numeric(12,2)`
porque float não representa centavos corretamente.

**Cache:** cache-aside apenas no `GET /produtos/{id}`, com TTL configurável. Toda escrita
apaga a chave **depois do commit**. Apagar é mais seguro do que regravar: evita sobrescrever
um valor novo com um antigo, e a próxima leitura reconstrói a partir do banco. Se o Redis
falhar, a aplicação degrada para o Postgres em vez de responder 500. A listagem não é
cacheada para não criar uma chave por combinação de filtros.

**Fila e worker:** `arq` com Redis. O `POST` e o `PATCH` (quando o estoque muda) enfileiram
`verificar_estoque_baixo` depois da persistência. O worker relê o produto do banco, compara
com `LOW_STOCK_THRESHOLD` e loga o alerta. Reler o banco evita alertar sobre um estoque que
já foi reposto entre o enqueue e a execução. Hoje o alerta é apenas log; persistir em
tabela está nas limitações.

**Testes:** 16 testes herméticos (SQLite, fakeredis e `FakeArq`), cobrindo health, auth,
CRUD, filtros, paginação, validação e enfileiramento. O processamento real do worker foi
validado manualmente no Docker.

---

## Parte 4 — Docker e orquestração (Q7)

**Dockerfile:** multi-stage. O estágio de build instala as dependências com `uv`; o de
runtime copia só o resultado, roda como usuário `app` (não-root) e não carrega o
compilador. A mesma imagem é usada pela API e pelo worker, mudando apenas o `command`.

**Compose:** quatro serviços — `api`, `worker`, `postgres` e `redis`. Postgres e Redis
têm healthcheck e as portas ficam restritas a `127.0.0.1`. API e worker usam
`depends_on` com `condition: service_healthy`, então não sobem antes do banco aceitar
conexão. A API tem healthcheck em `/health`; o worker usa `arq ... --check`.

**Subida em um comando:** `docker compose up --build -d`. O comando do `api` executa
`alembic upgrade head`, `python -m scripts.seed` e depois o Uvicorn. O worker executa
`arq app.worker.settings.WorkerSettings`. Um clone limpo sobe o schema, os usuários e os
produtos sem passo manual.

**Configuração:** tudo vem do `.env` (`DB_*`, `REDIS_URL`, `JWT_SECRET`,
`CACHE_TTL_SECONDS`, `LOW_STOCK_THRESHOLD`). O `.env` está no `.gitignore` e no
`.dockerignore`; o repositório versiona apenas `.env.example`.

**Limitações:** não há serviço separado de migration (`init`); é a API que aplica. Em
produção isso normalmente vira um step de release ou um job dedicado, para não misturar
migração com startup da aplicação.

---

## Parte 5 — IA

### Q8 — Agente determinístico

Endpoint implementado: `POST /agente/perguntar`, protegido por JWT.

O fluxo é um pipeline de uma passada, sem LLM:

```
pergunta → interpretar() → Intencao(campo, operador, valor)
         → traduzir para filtros → ProdutosRepository → resposta JSON
```

Exemplo:

```json
{"pergunta": "Quais produtos estão com estoque abaixo de 10 unidades?"}
```

```json
{
  "pergunta": "Quais produtos estão com estoque abaixo de 10 unidades?",
  "interpretacao": {
    "campo": "quantidade_em_estoque",
    "operador": "<",
    "valor": 10
  },
  "total": 2,
  "produtos": [
    {"id": 2, "nome": "Caderno 200 folhas", "preco": "19.90", "quantidade_em_estoque": 8},
    {"id": 3, "nome": "Mouse USB", "preco": "49.90", "quantidade_em_estoque": 0}
  ]
}
```

Padrões aceitos:

| Pergunta | Interpretação |
|---|---|
| `estoque abaixo de 10` / `menor que 10` | `< 10` |
| `estoque acima de 20` / `maior que 20` | `> 20` |
| `estoque no máximo 10` / `até 10` | `<= 10` |
| `estoque no mínimo 3` / `a partir de 3` | `>= 3` |
| `estoque igual a 7` | `= 7` |
| `estoque baixo` | `<= LOW_STOCK_THRESHOLD` |

O parser normaliza maiúsculas e acentos antes de aplicar as regras. A intenção é
traduzida para `estoque_min`/`estoque_max` respeitando o operador (ex.: `< 10` vira
`estoque_max=9`), e a consulta reutiliza o `ProdutosRepository` da API.

Pergunta fora do escopo retorna **422** com exemplos aceitos.

Código: `app/agente/parser.py` e `app/api/v1/endpoints/agente.py`. Testes em
`tests/test_agente.py`.

**Limitação:** o agente cobre apenas estoque, uma condição por pergunta, sem contexto
conversacional. É intencional: a Q8 pede o padrão de arquitetura, não NLP sofisticado. A
Q9 descreve como o interpretador pode virar um LLM real sem mudar o executor.

### Q9 — LLM, function calling, MCP e guardrails

A Q8 é determinística: `app/agente/parser.py` transforma a pergunta em uma
`Intencao(campo, operador, valor)` e o endpoint usa essa intenção para consultar o
`ProdutosRepository`. Não há LLM.

A decisão central da Q9 é manter essa separação ao plugar um modelo:

```
pergunta
  → interpretador/planner   ← hoje: regras; amanhã: LLM
  → intenção/ação estruturada
  → validação/execução
  → JSON
```

O `interpretar()` atual é o ponto de extensão. Trocar regras por LLM significa substituir
o componente que produz a intenção, não o endpoint, o repository ou as permissões.

**Function calling**

Hoje a intenção é `{campo, operador, valor}`. Para um LLM, o contrato evoluiria para
ferramenta + argumentos:

```json
{
  "name": "consultar_estoque_baixo",
  "description": "Lista produtos com estoque igual ou abaixo de um limite. Use quando o usuário perguntar sobre falta, estoque baixo ou reposição.",
  "parameters": {
    "type": "object",
    "properties": {"limite": {"type": "integer", "minimum": 0}},
    "required": ["limite"],
    "additionalProperties": false
  }
}
```

Esse schema seria gerado a partir de Pydantic, não escrito à mão. A descrição é escrita
para o modelo, porque é ela que orienta a escolha da ferramenta. O backend valida os
argumentos antes de qualquer consulta.

A assimetria seria proposital: **muitas ferramentas de leitura, poucas de escrita**.
Escrita teria validação, permissão e chave de idempotência.

**MCP**

Usaria MCP para **clientes externos** — copiloto, assistente de desktop, automação de
outro time — descobrirem as mesmas ferramentas por um protocolo padrão. No agente interno,
não: se o backend já tem a ferramenta em processo, um servidor MCP adicionaria salto de
rede, latência e ponto de falha sem ganho.

O servidor MCP ficaria atrás do gateway, chamaria as APIs/serviços internos e propagaria a
identidade do usuário final. Ele não falaria com o banco e não implementaria regra de
negócio; seria tradutor de protocolo.

**Guardrails**

A regra: o modelo propõe, o backend valida, o humano confirma o que é destrutivo.

- lista fechada de ferramentas; nada de SQL livre;
- argumentos validados pelo schema antes de executar;
- permissão avaliada pelo usuário, não pelo agente;
- ação destrutiva pede confirmação **fora da conversa**, porque o modelo consegue induzir
  um “sim” na mensagem seguinte;
- números vêm sempre do resultado da ferramenta, nunca do texto do modelo;
- pergunta ambígua retorna “não entendi”, como o 422 atual, em vez de consultar no chute;
- a interpretação volta na resposta, como já acontece hoje;
- fallback para o `interpretar()` determinístico quando o modelo falhar ou vier com baixa
  confiança.

**Custo, latência e observabilidade**

O que pesa não é a pergunta: é o **catálogo de ferramentas**, que vai em toda chamada. Por
isso: cache do prompt fixo, catálogo filtrado por contexto e permissão, modelo pequeno para
classificar e o grande só na dúvida, e regras antes do modelo. Timeout por chamada,
orçamento total e teto de gasto por usuário.

Registraria ferramenta escolhida, argumentos, tokens, custo, latência do modelo e da
ferramenta, versão do prompt e taxa de “não entendi”. Prompt de ERP carrega dado de cliente
e preço; log de conteúdo exige mascaramento, retenção curta e acesso restrito. O padrão é
registrar metadados e `trace_id`, não o payload inteiro.

**Limite atual:** MCP, tool calling formal e LLM são design, não implementação. O que existe
é a separação entre interpretar e executar, que é justamente o que permite evoluir sem
reescrever o domínio.

---

## Parte 6 — Perfil (Q10)

Eu recebo a proposta com entusiasmo. Gosto de aprender linguagem nova e meu trabalho é
desenvolver software e a linguagem é meio, não identidade. Se o problema pede Go, eu
mergulho. Já aprendi tecnologia nova por necessidade de projeto e não vejo isso como
obstáculo; vejo como parte do trabalho.

**Go faz sentido nesse cenário?** Para ingestão de alto volume, baixa latência, muita
concorrência e deploy em binário único, sim. Goroutines e o runtime enxuto ajudam, e o
binário simplifica a imagem e o deploy. Mas “muita concorrência” sozinho não decide: antes
de defender uma reescrita, olharia throughput, latência, idade do evento mais
antigo na fila, CPU, memória, tempo de banco e chamadas externas. Se o gargalo estiver no
PostgreSQL ou num serviço externo, Go não resolve. Também pesaria o custo de manter duas
linguagens: contratação, revisão, bibliotecas e operação.

Se eu discordasse, argumentaria com métricas e um protótipo pequeno, não com preferência
pessoal. E se os números mostrassem ganho real, mudaria de opinião sem problema.

**Como eu aprenderia.** Meu primeiro passo é **documentação**. Gosto muito de ler docs:
começaria pelo Tour of Go, Effective Go, a especificação da linguagem e a documentação da
biblioteca padrão, escrevendo exemplos pequenos enquanto leio. Depois partiria para um
consumidor de eventos isolado, com dados fictícios, validando payload, aplicando uma regra
e registrando o resultado. Só então entraria em concorrência de verdade: `context`,
canais, limites, backpressure, retries e idempotência. Rodaria `go test` e
`go test -race`, compararia com a versão Python sob a mesma carga.

A meta não é parecer especialista em duas semanas. É ler a documentação com critério,
entregar algo pequeno, testado e revisado, e ser transparente sobre o que ainda estou
aprendendo.

---

## Parte 7 — Portfólio (Q11)

**GitHub:** https://github.com/felipe-AGomes

**Projeto escolhido:** [job-scraper](https://github.com/felipe-AGomes/job-scraper)

**Problema que resolve:** extrair vagas de portais diferentes, que têm layouts, filtros e
paginações próprias, e consolidar tudo em uma planilha. Em vez de um script por site, o
scraper é configurado por conectores YAML: cada portal declara seus passos, seletores e
campos, e o mesmo motor executa todos.

**Principais decisões e por quê:**

- **Conectores YAML em vez de código por portal:** adicionar um site novo não exige mexer
  no motor de scraping.
- **Playwright/Chromium:** os portais dependem de JavaScript e iframes; um cliente HTTP
  simples não daria conta.
- **Locators declarativos** (`css`, `role`, `placeholder`, `text`) e ações (`click`, `fill`,
  `inner_text`, `get_value`, `attribute`): o conector descreve o fluxo, não implementa
  código.
- **Placeholders em runtime** (`{{term}}`, `{{next_page}}`): o mesmo conector serve para
  termos de busca e páginas diferentes.
- **Um sheet por conector no XLSX:** resultados separados por portal, fáceis de conferir.
- **Testes em dois níveis:** unitários para loader, replacers e relatório; E2E com Playwright
  e HTML mocks para o fluxo de scraping.
- **Termos de busca e relatórios fora do Git:** `find_job.json` e arquivos gerados ficam no
  `.gitignore`.

**O que eu faria diferente hoje:**

- persistir em banco em vez de XLSX, com deduplicação entre execuções;
- agendamento (cron) e retry com backoff por portal;
- rate limiting e detecção de mudança de layout: se um seletor para de encontrar
  resultados, isso deveria gerar alerta, não planilha vazia;
- logs estruturados e métricas por conector (duração, itens coletados, falhas);
- testes de contrato reais por portal, além dos mocks de HTML;
- remover os relatórios gerados do repositório e manter só exemplos (feito recentemente).

---

## Uso de IA

Usei IA como **copiloto e revisor**. O núcleo do código eu escrevia e usava a IA para
revisar, apontar erro e sugerir melhoria. Em algumas partes mais mecânicas — principalmente
os testes automatizados, o bootstrap do projeto, o Docker/Alembic e o rascunho do README —
deleguei a implementação à IA. Mesmo nessas partes, li, ajustei e validei o que entrou.

**O que eu escrevi, decidi e validei:**

- models, repositories, endpoints e schemas;
- contratos da API: login em JSON, `PATCH` para atualização, `DELETE` físico;
- regras de validação e limites de faixa dos filtros;
- estratégia de cache com invalidação por `DELETE` depois do commit;
- uso de `arq` e o ponto de enfileiramento no `POST`/`PATCH`;
- organização dos commits e o que entrava em cada um;
- testes manuais de login, CRUD, cache e worker no Docker;
- revisão do README e do histórico de commits.

**Onde a IA atuou:**

- revisão do código que eu escrevia, com sugestões e apontamentos;
- **testes automatizados**: a suíte foi escrita pela IA; eu defini os cenários que
  precisavam ser cobertos e validei o resultado;
- bootstrap, configuração de ferramentas, Docker e Alembic;
- primeira redação de partes do README.

**Correções durante o processo:**

- import circular no módulo de cache (o cache importava o schema do endpoint);
- ciclo de vida do cliente Redis, que voltou para o `lifespan` e passou a ser injetado;
- enqueue que estava no `GET` e foi movido para os endpoints de escrita, **depois do
  commit**;
- `FakeArq` nos testes, porque o `ASGITransport` não executa o `lifespan`;
- TTL configurável e validação de `preco_min > preco_max` / `estoque_min > estoque_max`.

Consigo explicar cada decisão e cada trecho que ficou no repositório. A responsabilidade
pelo que foi entregue é minha.
