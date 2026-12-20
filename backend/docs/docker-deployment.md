# Docker deployment

## Production

All backend processes use the same `fba_backend:latest` image. Docker Compose
selects the API, worker, beat, or Flower process with each service's `command`.

```shell
docker compose --env-file deploy/docker-compose/.env.docker up -d --build
```

PostgreSQL, Redis, and RabbitMQ expose health checks. Dependent processes start
only after their required infrastructure is healthy. Docker owns restart policy,
signal delivery, and the two-minute graceful-stop window; no process supervisor
runs inside the containers.

Application logs continue to go to stdout/stderr for `docker compose logs`.
The application's existing OpenTelemetry logging path to Alloy and Loki is
unchanged. The `/var/log/fba` mount remains for compatibility, but Supervisor's
rotated text files are no longer produced.

## Development

Use the development override to mount the source tree and enable Granian reload:

```shell
docker compose --env-file deploy/docker-compose/.env.docker \
  -f docker-compose.yml -f docker-compose.dev.yml up -d --build
```

After the initial image build, Python source edits do not require rebuilding the
image. Rebuild only when dependency or image-system-package inputs change.

## Granian and Uvicorn assessment

Granian remains the production and development server for this change.

- Existing deployment parameters rely on Granian-specific metrics, backpressure,
  backlog, worker kill timeout, and PID-file options. Keeping it preserves current
  runtime and observability behavior.
- The project already declares Granian directly and its CLI/run modules instantiate
  Granian. Replacing it would affect more than container orchestration.
- Uvicorn is present through FastAPI and is referenced by application logging and
  exception compatibility code, but the deployed server command does not use it.
- Both servers support ASGI and development reload. There is no current operational
  evidence that maintaining both as deployable choices causes duplicate process
  management or warrants a migration.

Conclusion: do not unify or replace the server in this optimization. A future
decision should be based on measured throughput, latency, shutdown behavior,
reload reliability, and observability parity under this application's workload.
