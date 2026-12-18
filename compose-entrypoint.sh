#!/usr/bin/env bash
set -eo pipefail

uv run -m manage migrate --noinput --skip-checks

# Compile translations, collect static files and install pretalx's prebuilt
# schedule-editor bundle into STATIC_ROOT.
uv run -m manage rebuild --silent

exec "$@"
