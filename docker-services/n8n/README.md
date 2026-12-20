# n8n

n8n and PostgreSQL run together in the Docker project "jobbots" (`docker-services/docker-compose.yml`).
Start or restart both:

```
docker-services\start_services.bat
```

Open http://localhost:5678. The login is in the project root `.env` (N8N_LOGIN_EMAIL / N8N_LOGIN_PASSWORD).
To update, change the n8n version in `docker-compose.yml`, then run the same file again.

Workflow: `linkedin/n8n_workflows/JobBots_AI_Flow.json`.
