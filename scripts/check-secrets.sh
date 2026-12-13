#!/bin/sh
set -eu

base=${CHECK_BASE:-}
case "$base" in
  ""|0000000000000000000000000000000000000000)
    # Local runs and new push refs have no event base.
    base=origin/main
    ;;
esac

base=$(git rev-parse --verify --end-of-options "$base^{commit}")
head=$(git rev-parse --verify --end-of-options "${CHECK_HEAD:-HEAD}^{commit}")

exec betterleaks git . --log-opts="--diff-merges=first-parent $base..$head" \
  --ignore-gitleaks-allow --gitleaks-ignore-path /dev/null --redact=100 --verbose
