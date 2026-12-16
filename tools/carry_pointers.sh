#!/usr/bin/env bash
# usage: GH_TOKEN=... tools/carry_pointers.sh RELEASE_DIR
# Copies the latest release's manifest-f<F>.json and .sig into RELEASE_DIR for every format this
# build does not make, so apps on an older format still find their last package on GitHub.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REL="${1:?usage: tools/carry_pointers.sh RELEASE_DIR}"
REPO="${GITHUB_REPOSITORY:-chiakich/ChiaKey-Lexicon-V2}"
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
mkdir "$T/latest"
gh release download --repo "$REPO" --dir "$T/latest" --pattern 'manifest-f*.json' --pattern 'manifest-f*.json.sig'
for m in "$T"/latest/manifest-f*.json; do
  name="$(basename "$m")"
  [ -f "$REL/$name" ] && continue
  IFS=$'\t' read -r version key files < <(python3 - "$m" <<'P'
import json, re, sys
m = json.load(open(sys.argv[1]))
assert m['format'] == int(re.search(r'manifest-f(\d+)\.json$', sys.argv[1]).group(1)), 'wrong format in pointer'
print(m['version'], m['key_id'], ' '.join(f['name'] for f in m['files']), sep='\t')
P
)
  { printf '3059301306072a8648ce3d020106082a8648ce3d030107034200'; tr -d '\n' < "$ROOT/keys/$key.pub"; } | xxd -r -p > "$T/pub.der"
  openssl pkey -pubin -inform DER -in "$T/pub.der" -out "$T/pub.pem"
  openssl base64 -d -A -in "$m.sig" -out "$T/sig.der"
  openssl dgst -sha256 -verify "$T/pub.pem" -signature "$T/sig.der" "$m" >/dev/null || { echo "$name: bad signature" >&2; exit 1; }
  # the data files stay in the release the pointer names, so that release must still have them
  assets="$(gh release view "$version" --repo "$REPO" --json assets --jq '.assets[].name')"
  for f in $files; do grep -qxF "$f" <<<"$assets" || { echo "$name: release $version has no $f" >&2; exit 1; }; done
  cp "$m" "$m.sig" "$REL/"
  echo "carried $name ($version)"
done
