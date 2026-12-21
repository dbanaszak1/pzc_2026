#!/usr/bin/env bash
set -euo pipefail
DATA_DIR=$1
BACKUP_DIR=$2
HOST=${3:-}
CONTAINER=${4:-pzc-dokumenty}
KEEP=3
LOG=${BACKUP_LOG:-$BACKUP_DIR/backup.log}

remote() { if [[ -n $HOST ]]; then ssh -o BatchMode=yes ${SSH_KEY:+-i "$SSH_KEY"} "$HOST" "$@"; else bash -c "$*"; fi; }
log() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG" >&2 || echo "$(date -u +%FT%TZ) $*" >&2; }

ID=$(date -u +%Y%m%dT%H%M%SZ)-$RANDOM
TMP=$BACKUP_DIR/.tmp-$ID.tar.gz
FINAL=$BACKUP_DIR/backup-$ID.tar.gz
stopped=0

cleanup() {
  rc=$?
  rm -f "$TMP"
  if (( stopped )); then remote "docker start $CONTAINER >/dev/null" || true; fi
  if (( rc != 0 )); then log "FAIL id=$ID rc=$rc"; fi
  exit $rc
}
trap cleanup EXIT

[[ -d $BACKUP_DIR && -w $BACKUP_DIR ]] || { echo "backup dir not writable: $BACKUP_DIR" >&2; exit 2; }
log "START id=$ID source=${HOST:-local}:$DATA_DIR"

if remote "docker inspect $CONTAINER >/dev/null 2>&1"; then
  remote "docker stop $CONTAINER >/dev/null"
  stopped=1
fi
remote "tar -czf - -C '$DATA_DIR' files metadata.json" > "$TMP"
if (( stopped )); then remote "docker start $CONTAINER >/dev/null && for i in \$(seq 50); do curl -sf localhost:8080/health >/dev/null && break; sleep 0.2; done"; stopped=0; fi

tar -tzf "$TMP" | grep -qx metadata.json
mv "$TMP" "$FINAL"
sha256sum "$FINAL" | sed "s|$BACKUP_DIR/||" > "$FINAL.sha256"
log "OK id=$ID file=$(basename "$FINAL") size=$(stat -c %s "$FINAL")"

mapfile -t complete < <(ls -1 "$BACKUP_DIR" | grep -E '^backup-[0-9TZ-]+\.tar\.gz$' | while read -r f; do [[ -f $BACKUP_DIR/$f.sha256 ]] && echo "$f"; done | sort -r)
for f in "${complete[@]:$KEEP}"; do
  rm -f "$BACKUP_DIR/$f" "$BACKUP_DIR/$f.sha256"
  log "RETENTION removed $f"
done
