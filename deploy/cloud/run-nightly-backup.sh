#!/bin/bash
# Nightly backup with the backup program of the release that is running now, so a
# release that changes a table layout brings the matching check along. Install
# root-owned (0700) outside the releases. Modes: run (default), --check-target.
set -euo pipefail
umask 077
ROOT=/opt/game-manage-cloud-managed
RELEASE=$(readlink -f "$ROOT/current")
[[ "$RELEASE" =~ ^"$ROOT"/releases/[0-9a-f]{40}$ ]] || exit 2
test -d "$RELEASE"
# Root runs this code: refuse a release that anyone else may change.
for path in "$ROOT" "$ROOT/releases" "$RELEASE" "$RELEASE/scripts/cloud/nightly_backup.py"; do
    [ "$(stat -c %U "$path")" = root ] || exit 2
    [ -z "$(find "$path" -maxdepth 0 -perm /022)" ] || exit 2
done
# The data location comes from the configuration the API was started with.
CONFIG=$(systemctl show game-manage-cloud-trial.service -p ExecStart --value |
    grep -oE -- '--config /etc/game-manage-cloud-trial/[A-Za-z0-9._-]+[.]toml' | sort -u | cut -d' ' -f2)
[ -n "$CONFIG" ] && [ "$(wc -l <<<"$CONFIG")" = 1 ] || exit 2
cd "$RELEASE"
export PYTHONPATH="$RELEASE" PYTHONDONTWRITEBYTECODE=1
exec "$RELEASE/.venv/bin/python" - "${1:-run}" "$CONFIG" <<'PY'
import sys,json,tomllib
from pathlib import Path
try:
    from scripts.cloud import nightly_backup as worker
    from scripts.cloud.backup import safe_path
    config=tomllib.loads(safe_path(sys.argv[2]).read_text(encoding="utf-8"))
    identity=safe_path(config["cloud_db_path"]); data=safe_path(config["cloud_data_root"])
    base=Path("/var/lib/game-manage-cloud-trial")
    if identity.name!="identity.db" or data.name!="data" or identity.parent!=data.parent or not identity.parent.is_relative_to(base):
        raise ValueError("unexpected_data_root")
    worker.LIVE=identity.parent
    if sys.argv[1]=="--check-target":
        print(json.dumps({"release":Path.cwd().name,"worker_module":worker.__file__,"identity":str(identity),"data_root":str(data),"key_exported":False}))
    elif sys.argv[1]=="run":
        worker.main()
    else:
        raise ValueError("unknown_mode")
except Exception:
    print("scheduled_backup_failed",file=sys.stderr)
    raise SystemExit(2)
PY
