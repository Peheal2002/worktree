# Sistema de venda de ingressos

Projeto acadêmico de venda de ingressos com Django, PostgreSQL, Celery e RabbitMQ. A requisição HTTP reserva a quantidade no banco e retorna o identificador da compra; pagamento, emissão e confirmação são executados em três filas independentes.

Identificador do projeto: `fila_orbita_7294`

## Arquitetura e fluxo

```mermaid
flowchart LR
    Browser[Cliente / painel] -->|HTTP| Django[Django]
    Django -->|transação: reserva e compra| PG[(PostgreSQL)]
    Django -->|tarefa pagamento| QP[[pagamentos]]
    QP --> WP[Worker de pagamentos]
    WP -->|aprovado| QI[[ingressos]]
    WP -->|recusado: devolve reserva| PG
    QI --> WI[Worker de ingressos]
    WI -->|ingressos emitidos| QN[[notificacoes]]
    QN --> WN[Worker de notificações]
    WN -->|compra concluída| PG
    Browser -->|consulta automática| Django
    QP -. broker .-> Rabbit[(RabbitMQ)]
    QI -. broker .-> Rabbit
    QN -. broker .-> Rabbit
```

| Fila | Responsabilidade | Worker |
|---|---|---|
| `pagamentos` | Simula pagamento (5–10 s), registra aprovado/recusado e libera reserva em caso de recusa | `worker-pagamentos` |
| `ingressos` | Emite um ingresso único por unidade comprada (3–5 s) | `worker-ingressos` |
| `notificacoes` | Registra a confirmação simulada para o e-mail do cliente | `worker-notificacoes` |

Workers usam ACK tardio, mensagens persistentes, `prefetch=1`, reentrega após perda do processo e até três novas tentativas com backoff. As tarefas guardam o identificador Celery da etapa e usam transações/índices únicos para permitir reprocessamento sem duplicar pagamentos, ingressos, notificações ou devoluções de reserva. A concorrência de venda é controlada por bloqueio da linha do evento (`select_for_update`) dentro da mesma transação que reserva os assentos.

## Executar com Docker Compose

Requisitos: Docker Engine e Docker Compose v2.

```sh
cp .env.example .env
docker compose up --build
```

O Compose inicia PostgreSQL, RabbitMQ com Management, Django e um worker dedicado por fila. A primeira inicialização aplica as migrações. Em outro terminal, crie o usuário administrativo e os eventos de demonstração:

```sh
docker compose exec web python manage.py createsuperuser
docker compose exec web python manage.py popular_demo
```

Endereços locais:

* Loja: http://localhost:8000/
* Painel administrativo e simulador de carga: http://localhost:8000/professor/
* Cadastro e gestão de eventos: http://localhost:8000/admin/
* RabbitMQ Management: http://localhost:15672/ (usuário/senha definidos em `.env`)

O painel e o simulador exigem uma sessão de usuário staff; entre primeiro em `/admin/`. A loja de eventos e o acompanhamento por UUID são públicos. Para apresentação, altere as credenciais de desenvolvimento em `.env`; não use os valores de exemplo fora de um ambiente local.

Workers são serviços independentes. Para testar o acúmulo e a retomada de mensagens:

```sh
docker compose stop worker-pagamentos
# faça compras; acompanhe a fila pagamentos no RabbitMQ Management
docker compose start worker-pagamentos
```

Para comparar um, dois e três consumidores de pagamento, mantenha `--concurrency=1` por processo e altere somente a réplica:

```sh
docker compose up -d --scale worker-pagamentos=1 worker-pagamentos
docker compose up -d --scale worker-pagamentos=2 worker-pagamentos
docker compose up -d --scale worker-pagamentos=3 worker-pagamentos
```

Use um evento novo com capacidade suficiente em cada medição, a mesma quantidade de compras e registre duração total e o pico/tempo de drenagem da fila `pagamentos` no RabbitMQ Management. O painel permite submeter 10, 50 ou 100 compras; a linha de comando equivalente é:

```sh
docker compose exec web python manage.py simular_compras --evento <ID> --quantidade 10
docker compose exec web python manage.py simular_compras --evento <ID> --quantidade 50
docker compose exec web python manage.py simular_compras --evento <ID> --quantidade 100
```

Cada compra de carga reserva um ingresso real no estoque e usa o mesmo fluxo da loja. Para demonstrar recusa e retentativa, marque as opções correspondentes no painel ou use `--forcar-recusa` e `--falhas-simuladas 1`.

### Registro dos ensaios de escalabilidade

Registre os valores medidos no seu computador de apresentação. O tempo de pagamento é sorteado entre 5 e 10 segundos; para uma comparação justa, use o mesmo tamanho de lote, capacidade disponível e quantidade de consumidores simultâneos em cada repetição.

| Compras | Workers pagamento | Duração até estado terminal | Pico da fila `pagamentos` | Observações |
|---:|---:|---:|---:|---|
| 50 | 1 | a medir | a medir | |
| 50 | 2 | a medir | a medir | |
| 50 | 3 | a medir | a medir | |

Os resultados dependem do hardware, do broker e da carga local; nenhum número de benchmark é apresentado como medição sem execução no ambiente de destino.

## Falhas e testes de apresentação

| Demonstração | Ação | Resultado |
|---|---|---|
| Compra aprovada | Compra normal | Status `CONCLUIDO`, ingressos e notificação registrados |
| Pagamento recusado | Marque a simulação de recusa | Status `PAGAMENTO_RECUSADO`, estoque devolvido uma única vez |
| Worker parado | Pare um worker e faça compras | Mensagens aguardam na fila dedicada |
| Worker reiniciado | Inicie novamente o worker | Mensagens pendentes são consumidas |
| Falha temporária | Configure falhas simuladas (1–3) | Retentativas automáticas e conclusão ou status `ERRO` |
| Demanda simultânea | Submeta várias compras para o mesmo evento | A disponibilidade não fica negativa nem vende além da capacidade |
| Acompanhamento | Abra a URL de acompanhamento da compra | Status e ingressos atualizam automaticamente |
| RabbitMQ | Abra Management → Queues and Streams | Profundidade da fila e consumidores ativos por fila |

Os estados persistidos são `AGUARDANDO_PAGAMENTO`, `PROCESSANDO_PAGAMENTO`, `PAGAMENTO_APROVADO`, `PAGAMENTO_RECUSADO`, `EMITINDO_INGRESSOS`, `AGUARDANDO_NOTIFICACAO`, `CONCLUIDO` e `ERRO`.

## Desenvolvimento local e testes

Python 3.12+ recomendado. Instale as dependências e configure as variáveis de banco e RabbitMQ (consulte `.env.example`):

```sh
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py popular_demo
python manage.py runserver
```

Inicie três workers em terminais separados:

```sh
celery -A config worker --loglevel=INFO --queues=pagamentos --concurrency=1
celery -A config worker --loglevel=INFO --queues=ingressos --concurrency=1
celery -A config worker --loglevel=INFO --queues=notificacoes --concurrency=1
```

Teste em ambiente local com SQLite (o padrão do Compose continua PostgreSQL):

```sh
DB_ENGINE=django.db.backends.sqlite3 POSTGRES_DB=:memory: python manage.py test
```

O pagamento e o e-mail são simulados; o backend de e-mail é o console. Para o fluxo acadêmico, a emissão fica registrada no banco e os códigos são exibidos ao cliente.
