.PHONY: up down install install-backend install-frontend backend frontend

up: ## Start both frontend and backend
	@echo "Starting backend..."
	@cd backend && source venv/bin/activate && uvicorn main:app --reload --port 8000 &
	@echo "Starting frontend..."
	@cd frontend && npm run dev &
	@echo ""
	@echo "Reels Generator running:"
	@echo "  Frontend → http://localhost:5173"
	@echo "  Backend  → http://localhost:8000"
	@echo ""
	@echo "Press Ctrl+C to stop"
	@wait

down: ## Stop all servers
	@pkill -f "uvicorn main:app" 2>/dev/null || true
	@pkill -f "vite" 2>/dev/null || true
	@echo "Servers stopped"

install: install-backend install-frontend ## Install all dependencies

install-backend: ## Install backend dependencies
	cd backend && python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt

install-frontend: ## Install frontend dependencies
	cd frontend && npm install

status: ## Show running server status
	@echo "Backend (uvicorn :8000):"
	@ps aux | grep "[u]vicorn main:app" | grep -v "/bin/sh" | awk '{printf "  PID %-8s running\n", $$2}' || true
	@if ! ps aux | grep "[u]vicorn main:app" | grep -v "/bin/sh" | grep -q .; then echo "  not running"; fi
	@echo "Frontend (vite :5173):"
	@ps aux | grep "[v]ite" | grep "node" | awk '{printf "  PID %-8s running\n", $$2}' || true
	@if ! ps aux | grep "[v]ite" | grep -q "node"; then echo "  not running"; fi

test: test-backend test-frontend ## Run all tests

test-backend: ## Run backend tests
	cd backend && source venv/bin/activate && pytest tests/ -v

test-frontend: ## Run frontend tests
	node frontend/tests/test_app.js

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  make %-16s %s\n", $$1, $$2}'
