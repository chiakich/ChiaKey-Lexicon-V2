#!/usr/bin/env bash
# usage: LEXICON_SIGNING_KEY=<PEM> tools/sign_manifest.sh PACKAGE_DIR
# Signs PACKAGE_DIR/manifest.json into manifest.json.sig (base64 of a DER ECDSA P-256 / SHA-256
# signature) and checks it against keys/<key_id>.pub, so a wrong secret fails here, not on users.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DIR="${1:?usage: tools/sign_manifest.sh PACKAGE_DIR}"
: "${LEXICON_SIGNING_KEY:?LEXICON_SIGNING_KEY is not set}"
KEY_ID="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["key_id"])' "$DIR/manifest.json")"
PUB="$ROOT/keys/$KEY_ID.pub"
[ -f "$PUB" ] || { echo "no public key keys/$KEY_ID.pub" >&2; exit 1; }
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
( umask 077; printf '%s\n' "$LEXICON_SIGNING_KEY" > "$T/key.pem" )
openssl dgst -sha256 -sign "$T/key.pem" -out "$T/sig.der" "$DIR/manifest.json"
# SubjectPublicKeyInfo header for an uncompressed P-256 point
{ printf '3059301306072a8648ce3d020106082a8648ce3d030107034200'; tr -d '\n' < "$PUB"; } | xxd -r -p > "$T/pub.der"
openssl pkey -pubin -inform DER -in "$T/pub.der" -out "$T/pub.pem"
openssl dgst -sha256 -verify "$T/pub.pem" -signature "$T/sig.der" "$DIR/manifest.json" >/dev/null \
  || { echo "signature does not verify against keys/$KEY_ID.pub" >&2; exit 1; }
base64 < "$T/sig.der" | tr -d '\n' > "$DIR/manifest.json.sig"
echo "signed with $KEY_ID"
