# make runs recipes in /bin/sh, which ignores zsh aliases, so a bare
# python3 here can be a different interpreter from the one in your
# terminal. Name the version the project is built on. Override with
# make venv PYTHON=python3.13
PYTHON ?= python3.12

.PHONY: up down nuke ps logs psql migrate migrate-status venv seed purge-synthetic api-rebuild api-logs collector-logs smoke-span topics kafka-logs peek-traces

up:
	docker compose up -d --wait

down:
	docker compose down

nuke:
	docker compose down -v

ps:
	docker compose ps

logs:
	docker compose logs -f

psql:
	docker compose exec postgres sh -c 'psql -U "$$POSTGRES_USER" -d "$$POSTGRES_DB"'

migrate:
	./scripts/migrate.sh

migrate-status:
	docker compose exec postgres sh -c 'psql -U "$$POSTGRES_USER" -d "$$POSTGRES_DB" -c "SELECT version, applied_at FROM schema_migrations ORDER BY version;"'

venv:
	$(PYTHON) -m venv .venv
	.venv/bin/pip install --upgrade pip
	.venv/bin/pip install -r requirements.txt

seed:
	.venv/bin/python scripts/seed.py $(ARGS)

purge-synthetic:
	.venv/bin/python scripts/seed.py --purge-only

api-rebuild:
	docker compose up -d --build api

api-logs:
	docker compose logs -f api

collector-logs:
	docker compose logs -f otel-collector

smoke-span:
	$(PYTHON) scripts/send_test_span.py

topics:
	./scripts/create_topics.sh

kafka-logs:
	docker compose logs -f kafka

# Reads from the beginning with a throwaway group, so it commits nothing.
peek-traces:
	docker compose exec -T kafka /opt/kafka/bin/kafka-console-consumer.sh \
		--bootstrap-server localhost:9092 --topic logwatch.otel.traces.v1 \
		--from-beginning --timeout-ms 10000 \
		--formatter-property print.partition=true \
		--formatter-property print.offset=true \
		--formatter-property print.key=true | $(PYTHON) scripts/peek_traces.py
