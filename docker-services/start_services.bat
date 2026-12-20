@echo off
REM Start the "jobbots" Docker project: postgres (127.0.0.1:5433) and n8n (http://localhost:5678)
cd /d "%~dp0.."
docker volume create jobbots_pgdata >nul
docker volume create n8n_n8n-data >nul
docker compose --env-file .env -f docker-services\docker-compose.yml up -d --wait
docker compose --env-file .env -f docker-services\docker-compose.yml ps
