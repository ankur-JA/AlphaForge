# Operations

## Schedules (Asia/Kolkata)

- Daily 18:00: broker sync, EOD prices, validation, features, scores, regime, recommendations.
- Saturday 09:00: portfolio health and data-quality report.
- Monthly day 5, 10:00: SIP allocation proposal. Holidays require exchange-calendar adjustment.

Use a single scheduler leader or an external orchestrator such as Kubernetes CronJobs/Airflow.
Every task needs an idempotency key and a `job_runs` record. Alert on stale prices, failed broker
sync, score coverage loss, constraint breaches, drawdown thresholds, and recommendation drift.

## Secrets

Development reads `.env`. Production must inject Groww and LLM secrets from a managed secret
store. Never persist credentials, access tokens, prompts containing personal account data, or
broker responses containing unnecessary identifiers in logs.

## Backups and retention

- PostgreSQL: encrypted daily backups plus point-in-time recovery.
- Raw market/fundamental files: immutable object storage with checksums.
- Redis: no recovery requirement.
- Retain recommendation inputs, model version, and rationale for the full investment horizon.

