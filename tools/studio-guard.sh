#!/bin/sh
# Closes Roblox Studio before the computer runs out of memory and the kernel picks a victim itself (on 2026-12-22 it took Studio and Firefox).
#   systemd-run --user --collect --unit=ifm-studio-guard "$PWD/tools/studio-guard.sh"        start it after Studio; it ends when Studio closes
# UNSAVED STUDIO CHANGES ARE LOST when it acts, as they would be in a kill by the kernel: save the place before a playtest.
# It acts after two readings in a row with less than 600 MB available and less than 1500 MB of swap free. GUARD_MB and GUARD_SWAP_MB
# change these limits (systemd-run needs --setenv=GUARD_MB=...); very high ones make it act at once, for a test.
set -eu
scopes() { systemctl --user list-units --no-legend --plain --type=scope 'app-flatpak-org.vinegarhq.Vinegar-*' | awk '{ print $1 }'; }
value() { awk -v k="$1:" '$1 == k { print int($2 / 1024) }' /proc/meminfo; }
low=0
while test -n "$(scopes)"; do
  a=$(value MemAvailable) s=$(value SwapFree)
  if test "$a" -lt "${GUARD_MB:-600}" && test "$s" -lt "${GUARD_SWAP_MB:-1500}"; then low=$((low + 1)); else low=0; fi
  if test $low -ge 2; then
    echo "critical: $a MB available, $s MB of swap free. Closing Studio"
    systemctl --user stop $(scopes)              # the launcher (ifm-studio) only holds Rojo; Studio lives in this scope
    systemctl --user stop ifm-studio 2>/dev/null || true          # usually gone by itself already
    exit
  fi
  sleep 1
done
