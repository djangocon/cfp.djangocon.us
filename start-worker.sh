#!/bin/sh
# Starts the "worker" entry in PRODUCTION_PROCESSES (django-prodserver), which
# runs pretalx's Celery worker (pretalx.celery_app) in this process. `exec`
# makes it PID 1's replacement so the container's stop signal reaches Celery
# and it shuts down cleanly, instead of being killed after the stop timeout.
exec uv run --no-sync -m manage worker worker
