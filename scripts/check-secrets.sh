#!/bin/sh
set -eu

base=${CHECK_BASE:-origin/main}
if [ "$base" = "0000000000000000000000000000000000000000" ]; then
  # A new push ref has no previous tip.
  base=origin/main
fi

base=$(git rev-parse --verify --end-of-options "$base^{commit}")
head=$(git rev-parse --verify --end-of-options "${CHECK_HEAD:-HEAD}^{commit}")

exec betterleaks git . --log-opts="--diff-merges=first-parent $base..$head" \
  --ignore-gitleaks-allow --gitleaks-ignore-path /dev/null --redact=100 --verbose
