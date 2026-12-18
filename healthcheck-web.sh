#!/bin/sh
# Healthy only when pretalx's /healthcheck/ answers 200. It queries the
# database and round-trips a value through the Redis cache. `curl -f` alone
# treats a redirect (an SSL or login redirect, 301/302) as success, which would
# pass without either check ever running.
status=$(curl -s -o /dev/null -w '%{http_code}' --max-time 4 http://localhost:8000/healthcheck/)
[ "$status" = "200" ] && exit 0
echo "/healthcheck/ returned ${status:-no response}"
exit 1
