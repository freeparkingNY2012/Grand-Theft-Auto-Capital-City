#!/usr/bin/env bash
# Checks the machine for what the project needs. Exit 0 if required tools exist.
set -u
ok=0; fail=0
check() { if eval "$2" >/dev/null 2>&1; then echo "OK    $1"; else echo "MISS  $1"; fail=$((fail+1)); fi; }
check "git"                 "command -v git"
check "python3 (>=3.10)"    "python3 -c 'import sys; assert sys.version_info>=(3,10)'"
check "Godot 4.4.x (GODOT env or tools/bin/godot; run tools/get_godot.sh if missing)" "\${GODOT:-tools/bin/godot} --version | grep -q '^4.4'"
check "xvfb-run (for headless screenshots)" "command -v xvfb-run"
if command -v gh >/dev/null 2>&1; then echo "OK    GitHub CLI gh"; else echo "WARN  GitHub CLI gh missing (needed only to publish releases by hand; CI does it)"; fi
GPU=$(ls /dev/dri 2>/dev/null | head -1); echo "INFO  GPU device: ${GPU:-none (screenshots use software rendering)}"
echo "INFO  RAM: $(free -m 2>/dev/null | awk '/Mem/{print $7" MB available"}')"
[ "$fail" -eq 0 ] && echo "doctor: required tools present" || echo "doctor: $fail required tool(s) missing"
exit "$fail"
