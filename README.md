# cfp.djangocon.us

The DjangoCon US call for proposals, running [pretalx](https://pretalx.com/).

This is a thin wrapper around the `pretalx` package from PyPI, built from
[django-startproject](https://github.com/jefftriplett/django-startproject):
we don't fork pretalx, we pin a release in `pyproject.toml` and add our own
settings, Docker images and deployment around it.

Live at <https://cfp.defna.org> (and later <https://cfp.djangocon.us>).

> [!IMPORTANT]
> This repository is public. Never commit secrets. Every secret is a Coolify
> environment variable.

## How it fits together

- `config/settings.py` imports `pretalx.settings` and overrides a few values
  from the environment (`SECRET_KEY`, `DATABASE_URL`, `REDIS_URL`, Sentry).
  Everything else is pretalx's own `PRETALX_*` configuration, documented at
  <https://docs.pretalx.org/administrator/configure/>.
- `config/urls.py` serves pretalx plus `/version.txt`, and serves uploads from
  `/media/` itself, since there is no nginx in front of the app.
- The Django admin is at `/django-admin/` (set `ADMIN_URL` to move it) and is
  superuser-only. It's separate from pretalx's own instance admin at
  `/orga/admin/`. django-scopes is turned off for admin requests so it can
  browse every event's data.
- **web** runs gunicorn through django-prodserver (`start-web.sh`), after
  running migrations. Health check: pretalx's `/healthcheck/`, which checks the
  database and Redis.
- **worker** runs pretalx's Celery worker (`start-worker.sh`), for email and
  other background tasks.
- **Redis** is required: pretalx uses it for its cache and sessions, and as the
  Celery broker.
- Uploads, logs and HTML exports go in `PRETALX_DATA_DIR` (`/data` in the
  images). In production that is a persistent directory shared by web and
  worker.

## Local development

```shell
just bootstrap      # create .env, lock, build images
just up             # http://localhost:8000/
just init           # create the first admin user and organiser
just test
just lint
```

The organiser backend is at <http://localhost:8000/orga/>. In development,
email is printed to the web container's console.

## Deployment (Coolify)

Two Dockerfile applications built from the `production` branch, which CI
force-pushes after tests pass on `main`:

| App          | Dockerfile           | Port | Domain                  |
|--------------|----------------------|------|-------------------------|
| `cfp:web`    | `/Dockerfile.web`    | 8000 | `https://cfp.defna.org`, `https://cfp.djangocon.us` |
| `cfp:worker` | `/Dockerfile.worker` | —    | —                       |

Both mount the same host directory at `/data` (Persistent Storage, directory
mount) so the worker can read and write uploads.

Environment variables (set them on both apps; values live only in Coolify):

| Variable                   | Notes                                                        |
|----------------------------|--------------------------------------------------------------|
| `SECRET_KEY`               | Long random string. Must be the same on web and worker.      |
| `DATABASE_URL`             | `postgres://user:password@host:5432/dbname`                  |
| `REDIS_URL`                | `redis://:password@host:6379/0`                              |
| `PRETALX_SITE_URL`         | `https://cfp.defna.org`                                      |
| `PRETALX_MAIL_FROM`        | e.g. `cfp@djangocon.us`                                      |
| `PRETALX_MAIL_HOST`        | SMTP host                                                    |
| `PRETALX_MAIL_PORT`        | e.g. `587`                                                   |
| `PRETALX_MAIL_USER`        | SMTP user                                                    |
| `PRETALX_MAIL_PASSWORD`    | SMTP password                                                |
| `PRETALX_MAIL_TLS`         | `True` for STARTTLS on 587                                   |
| `PRETALX_LOGGING_EMAIL`    | Optional: who gets error emails                              |
| `PRETALX_TIME_ZONE`        | Optional, default `UTC`                                      |
| `ADMIN_URL`                | Optional Django admin path, default `django-admin/`          |
| `SENTRY_DSN`               | Optional                                                     |
| `WEB_CONCURRENCY`          | gunicorn workers, default `3`                                |
| `WORKER_CONCURRENCY`       | Celery processes, default `2`                                |

pretalx needs no Celery beat. Its periodic work runs from Coolify Scheduled
Tasks on the web app:

| Task          | Frequency     | Command                                    |
|---------------|---------------|--------------------------------------------|
| runperiodic   | `*/5 * * * *` | `uv run --no-sync -m manage runperiodic`   |
| clearsessions | `0 4 1 * *`   | `uv run --no-sync -m manage clearsessions` |

After the first deploy, create the admin user from the web app's terminal:

```shell
uv run --no-sync -m manage init
```

### Moving to cfp.djangocon.us

The web app already serves both `https://cfp.defna.org` and
`https://cfp.djangocon.us`. Traefik gets the cfp.djangocon.us certificate once
its DNS points at the server (178.156.210.152). Then either:

- set the DjangoCon US event's **custom domain** to `https://cfp.djangocon.us`
  in pretalx (event settings), keeping cfp.defna.org as the organiser site, or
- make it the whole site: set `PRETALX_SITE_URL=https://cfp.djangocon.us` on
  both apps and redeploy.

### Upgrading pretalx

Bump the pin in `pyproject.toml`, run `just lock`, read the
[changelog](https://docs.pretalx.org/changelog/), and push. Migrations run on
web start.
