# Makefile

.PHONY: up down clean logs backend worker frontend

# Bring up the Docker containers with build
up:
	docker compose up --build

# Bring down the Docker containers
down:
	docker compose down

# Clean up Docker volumes
clean:
	docker compose down -v

# Tail the Docker logs
logs:
	docker compose logs -f

# Run the backend service
backend:
	docker compose run --rm backend bash

# Run the worker service
worker:
	docker compose run --rm worker bash

# Run the frontend service
frontend:
	docker compose run --rm frontend bash
