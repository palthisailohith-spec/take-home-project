.DEFAULT_GOAL := up

.PHONY: up down logs health test

up:
	docker compose up --build -d --wait --wait-timeout 60

down:
	docker compose down

logs:
	docker compose logs --follow --tail=100 app

health:
	curl --fail --silent --show-error --max-time 5 http://localhost:8000/healthz
	@printf '\n'

test:
	docker build --target test --tag tiny-http:test .
	docker run --rm tiny-http:test
