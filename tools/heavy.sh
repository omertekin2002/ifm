#!/bin/sh
# Runs one memory-hungry job at a time, and only when there is room for it.
#   tools/heavy.sh [--need MB] [--without-studio] COMMAND [ARGUMENT ...]
# Every checkout and agent on the computer shares the lock. The job starts once MB (default 1000) plus a reserve of 600 MB is available.
# --without-studio refuses to start beside Roblox Studio, whose playtests can take the rest of the memory later on.
# Exit code 75: no room or no turn within IFM_WAIT seconds (default 100), nothing was run. IFM_FORCE=1 skips all checks.
set -eu
need=1000 studio=allowed
while :; do case "${1-}" in
  --need) need=$2; shift 2 ;;
  --without-studio) studio=refused; shift ;;
  *) break ;;
esac; done
test $# -gt 0 || { echo "usage: tools/heavy.sh [--need MB] [--without-studio] COMMAND ..." >&2; exit 2; }
# already inside a job, told not to check, or a computer without these tools (macOS): just run it
if test -n "${IFM_HEAVY-}${IFM_FORCE-}" || ! test -r /proc/meminfo || ! command -v flock >/dev/null; then exec "$@"; fi

available() { awk '/^MemAvailable/ { print int($2 / 1024) }' /proc/meminfo; }
studio_open() { systemctl --user list-units --no-legend --plain --type=scope 'app-flatpak-org.vinegarhq.Vinegar-*' 2>/dev/null | grep -q .; }
if test $studio = refused && studio_open; then
  echo "heavy: Roblox Studio is open. Save and close it first, or set IFM_FORCE=1. Not run: $*" >&2; exit 75
fi
until=$(($(date +%s) + ${IFM_WAIT:-100}))
exec 9>"${XDG_RUNTIME_DIR:-/tmp}/ifm-heavy.lock"
flock -n 9 || { echo "heavy: waiting for another heavy job" >&2; flock -w "${IFM_WAIT:-100}" 9 || { echo "heavy: still no turn. Not run: $*" >&2; exit 75; }; }
said=
while have=$(available); test "$have" -lt $((need + 600)); do
  test -n "$said" || { echo "heavy: waiting for memory: $have MB available, $((need + 600)) MB wanted" >&2; said=1; }
  test "$(date +%s)" -lt $until || { echo "heavy: only $have MB available. Not run: $*" >&2; exit 75; }
  sleep 2
done
# the lock belongs to this shell, not to the job: a server the job leaves behind must not keep it
IFM_HEAVY=1 "$@" 9>&-
