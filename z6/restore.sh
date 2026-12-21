#!/usr/bin/env bash
set -euo pipefail
BACKUP=$1
TARGET=$2
HOST=${3:-}
CONTAINER=${4:-pzc-dokumenty}

remote() { if [[ -n $HOST ]]; then ssh -o BatchMode=yes ${SSH_KEY:+-i "$SSH_KEY"} "$HOST" "$@"; else bash -c "$*"; fi; }

(cd "$(dirname "$BACKUP")" && sha256sum -c "$(basename "$BACKUP").sha256" >&2)
remote "docker rm -f $CONTAINER >/dev/null 2>&1 || true"
remote "rm -rf '$TARGET' && mkdir -p '$TARGET'"
remote "tar -xzf - -C '$TARGET'" < "$BACKUP"
remote "chown -R 1000:1000 '$TARGET'"
if remote "docker image inspect pzc-dokumenty >/dev/null 2>&1"; then
  remote "docker run -d --name $CONTAINER -p 127.0.0.1:8080:8080 -e STORAGE=file -e DATA_DIR=/data -v '$TARGET':/data pzc-dokumenty >/dev/null"
fi
echo "restored $(basename "$BACKUP") to ${HOST:-local}:$TARGET" >&2
