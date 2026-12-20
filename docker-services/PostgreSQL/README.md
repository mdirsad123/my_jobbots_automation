# JobBot PostgreSQL

PostgreSQL and n8n run together in the Docker project "jobbots" (`docker-services/docker-compose.yml`).
Settings come from the `.env` in the project root (`POSTGRES_*`). Run from the project root:

```
docker-services\start_services.bat
docker exec -it jobbots_postgres psql -U jobbots -d jobbots_db
```

Backup:

```
docker exec jobbots_postgres pg_dump -U jobbots -d jobbots_db -Fc -f /tmp/jobbots.dump
docker cp jobbots_postgres:/tmp/jobbots.dump docker-services/backups/
```

For DBeaver: host `127.0.0.1`, port `5433`, database and user from `.env`.
