#!/bin/sh
# Healthy only if a Celery worker is actually running in this container.
#
# start-worker.sh runs Celery through django-prodserver's `manage worker
# worker`, which starts the worker in-process, so that is the command line to
# look for (Celery's forked pool processes share it).
for cmdline in /proc/[0-9]*/cmdline; do
    if tr '\0' ' ' < "$cmdline" 2>/dev/null | grep -q "manage worker worke[r]"; then
        exit 0
    fi
done

echo "No Celery worker (manage worker worker) is running in this container"
exit 1
