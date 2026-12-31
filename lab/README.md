# Performance TPs on WSL

Run from the repository root in a Linux filesystem with Docker Desktop running, WSL integration enabled for this distribution and Compose v2 available. Use a dedicated clone. The workshop uses fixed container names, so stop any other copy first. Keep both the development credentials and the demo store local.

```bash
docker info
docker compose version
bash lab/run up
docker compose ps
bash lab/run browser
```

The first command in the lab script copies .env.example only if .env is absent. It selects microservices, builds and waits for the stack, creates a demo user and six missing products, builds JMeter and runs four HTTP checks. A second run preserves the database. The optional browser command downloads a larger Chromium image and checks search, details and the cart at desktop and phone widths without ordering.

Open http://localhost:8080 on Windows. Search for Halo, open Halo 01, add it, remove it, add it again and confirm the order. The shared demo cart belongs to demo@atelier.test. For concurrent write tests, allocate a distinct account per virtual user. A successful checkout changes database state. One product replica is sufficient for the TPs and cannot demonstrate replica balancing. Port 8080 is reserved for the storefront when using microservices. Do not start the monolith alongside it.

## Targets

| Component | Windows or WSL | Inside the JMeter container |
|---|---|---|
| Shop and API proxy | localhost:8080 | storefront:80 |
| Users | localhost:8081 | user-service:8081 |
| Products | localhost:8082 | product-service:8082 |
| Cart and orders | localhost:8083 | order-service:8083 |
| PostgreSQL | localhost:5432 | postgres:5432 |
| Optional PerfMon | localhost:4444 | perfmon:4444 |

Grafana is on http://localhost:3000, Prometheus on http://localhost:9090, pgAdmin on http://localhost:5050 and cAdvisor on http://localhost:8088. Check Prometheus targets and the Grafana Microservices dashboard before measurement. Docker Desktop runs Linux in a VM. Linux metrics describe the VM or containers. They cannot establish Windows drive C usage. The legacy PerfMon agent may lack some counters. Start it separately with `bash lab/run perfmon` and verify its logs before TP2. For Windows-specific counters use a Windows agent and host.docker.internal from the container.

## Campaigns

Put each prepared JMX in lab/plans. Run `bash lab/run test NAME.jmx` with optional -J parameters. The CLI image contains PostgreSQL JDBC, Custom Thread Groups, PerfMon, Console Status Logger, AutoStop and basic graphs. Use jdbc:postgresql://postgres:5432/ecommercedb with the local .env settings for the default database. Use isolated tables for TP7. Chrome and its BlazeMeter extension run on Windows for recording. Export the recording into lab/plans and change localhost:8080 to storefront:80 for container replay. Check dynamic IDs before replay. JMeter replays HTTP requests, not browser rendering.

Each run creates lab/results/<plan>-<UTC timestamp>-<pid>/ with results.jtl, jmeter.log, html/index.html, commit.txt and services.txt. Keep the JTL, workload settings, screenshots and matching monitoring window for each ISTQB report. Check the error rate even if the JMeter command exits successfully. Smoke runs are for readiness only.

## Troubleshooting

```bash
docker compose ps -a
docker compose logs --tail=100 storefront user-service product-service order-service postgres
docker stats --no-stream
bash lab/run seed
bash lab/run smoke
bash lab/run stop
```

Stop preserves volumes. The first build requires outbound access to container registries, Maven Central, Apache archives and the JMeter plugin repository. Build the optional browser image only for verification. Keep it stopped during measurements.
