#!/bin/sh
# Runs a command only if its inputs or outputs differ from the last successful run.
#   tools/if-changed.sh NAME INPUT ... --out OUTPUT ... -- COMMAND [ARGUMENT ...]
# Inputs and outputs are files or folders, compared by content (not by date, so that a restored older export counts as a change).
# Fingerprints are kept in web/.stamps/NAME. FORCE=1 always runs the command.
set -eu
stamp=$(cd "$(dirname "$0")/.." && pwd)/web/.stamps/$1; shift
list=$(mktemp -d); trap 'rm -rf "$list"' EXIT
into=$list/in; : > "$list/in"; : > "$list/out"
while test "$1" != --; do if test "$1" = --out; then into=$list/out; else echo "$1" >> "$into"; fi; shift; done
shift
# contents and names of everything listed; a missing file is part of the picture, not an error
print() { while IFS= read -r p; do if test -e "$p"; then find -L "$p" -type f -print0 | LC_ALL=C sort -z | xargs -0 -r sha256sum; else echo "missing $p"; fi; done < "$1" | sha256sum | cut -c1-64; }
before=$(print "$list/in")
if test -z "${FORCE-}" && test -f "$stamp" && test "$(cat "$stamp")" = "$before $(print "$list/out")"; then echo "unchanged, skipped: $*"; exit 0; fi
rm -f "$stamp"
"$@"
mkdir -p "$(dirname "$stamp")"
# inputs edited during the run: leave no stamp, so that the next run looks again
if test "$(print "$list/in")" = "$before"; then echo "$before $(print "$list/out")" > "$stamp"; fi
