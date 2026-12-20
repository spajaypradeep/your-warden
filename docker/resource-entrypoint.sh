#!/bin/sh
set -eu

CONTROL_DIR=/control
deadline=$(( $(date +%s) + 30 ))
while [ ! -s "$CONTROL_DIR/service-public.pem" ] || [ ! -s "$CONTROL_DIR/service.token" ]; do
  if [ "$(date +%s)" -ge "$deadline" ]; then
    echo "Resource service did not receive generated demo control material." >&2
    exit 1
  fi
  sleep 1
done

exec python -m warden_v2.resource_service_process \
  --bind-host 0.0.0.0 \
  --port 8080 \
  --workspace /srv/your-warden/protected \
  --public-key "$CONTROL_DIR/service-public.pem" \
  --token-file "$CONTROL_DIR/service.token" \
  --state-db /var/lib/your-warden/resource-capabilities.sqlite3 \
  --policy-version phase4-capability-v1
