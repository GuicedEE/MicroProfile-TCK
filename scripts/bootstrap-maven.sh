#!/usr/bin/env bash
# Use the wrapper for every download so the repository SHA-256 pin is mandatory.
set -euo pipefail
grep -Eq '^distributionSha256Sum=[0-9a-f]{64}$' .mvn/wrapper/maven-wrapper.properties
for mirror in https://repo.maven.apache.org/maven2 https://maven-central.storage-download.googleapis.com/maven2 https://repo1.maven.org/maven2; do
  if MVNW_REPOURL="$mirror" MVNW_VERBOSE=true ./mvnw -v; then
    echo "MVNW_REPOURL=$mirror" >> "$GITHUB_ENV"
    exit 0
  fi
  sleep 5
done
echo "::error::Maven wrapper bootstrap failed on all mirrors"
exit 1
