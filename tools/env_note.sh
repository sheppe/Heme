#!/usr/bin/env bash
# One-line environment summary for perf/acceptance reports (tester report §4).
set -u -o pipefail

sanitize() {
    printf '%s' "$1" | tr '\n\t' '  '
}

cpu="$(awk -F': ' '/^model name/ { print $2; exit }' /proc/cpuinfo 2>/dev/null || true)"
nproc_val="$(nproc 2>/dev/null || echo unknown)"
ram_kb="$(awk '/^MemTotal:/ { print $2; exit }' /proc/meminfo 2>/dev/null || true)"
if [[ -n "$ram_kb" ]]; then
    ram_gb="$(awk -v k="$ram_kb" 'BEGIN { printf "%.1f", k / 1048576 }')"
else
    ram_gb="unknown"
fi
kernel="$(uname -r 2>/dev/null || echo unknown)"
governor_file="/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor"
if [[ -r "$governor_file" ]]; then
    governor="$(cat "$governor_file" 2>/dev/null || echo unknown)"
else
    governor="unknown"
fi
if command -v blood >/dev/null 2>&1; then
    blood_ver="$(blood --version 2>/dev/null | head -n 1 || true)"
else
    blood_ver="unavailable"
fi
[[ -n "$blood_ver" ]] || blood_ver="unavailable"
if command -v pdftoppm >/dev/null 2>&1; then
    poppler_ver="$(pdftoppm -v 2>&1 | head -n 1 || true)"
else
    poppler_ver="unavailable"
fi
[[ -n "$poppler_ver" ]] || poppler_ver="unavailable"
commit="$(git rev-parse HEAD 2>/dev/null || echo unknown)"
date_utc="$(date -u +%Y-%m-%dT%H:%M:%SZ 2>/dev/null || echo unknown)"
display="wayland=${WAYLAND_DISPLAY:-none} x11=${DISPLAY:-none} session=${XDG_SESSION_TYPE:-unknown}"

printf 'env: cpu=%s nproc=%s ram_gb=%s kernel=%s governor=%s blood=%s poppler=%s commit=%s date=%s display=%s\n' \
    "$(sanitize "$cpu")" "$(sanitize "$nproc_val")" "$(sanitize "$ram_gb")" "$(sanitize "$kernel")" \
    "$(sanitize "$governor")" "$(sanitize "$blood_ver")" "$(sanitize "$poppler_ver")" \
    "$(sanitize "$commit")" "$(sanitize "$date_utc")" "$(sanitize "$display")"
