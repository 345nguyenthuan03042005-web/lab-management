PYTHON ?= python

.PHONY: backend frontend migrate

backend:
	cd backend && $(PYTHON) manage.py runserver 127.0.0.1:8000

frontend:
	cd frontend && npm run dev

migrate:
	cd backend && $(PYTHON) manage.py migrate --run-syncdb
