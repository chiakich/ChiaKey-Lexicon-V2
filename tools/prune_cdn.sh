#!/usr/bin/env bash
# Deletes old package versions from R2 (chiakey/lexicon-v2/). GitHub keeps every release.
# FORMATS: formats VERSION was just mirrored to, space separated. A format left behind on an older version is
# retired and keeps only the version its pointer names.
set -euo pipefail
: "${R2_S3_ENDPOINT:?}" "${R2_BUCKET:?}" "${R2_ACCESS_KEY_ID:?}" "${R2_SECRET_ACCESS_KEY:?}"
: "${VERSION:?}" "${FORMATS:?}"
# The spare version covers clients that read the manifest just before it changed.
KEEP="${KEEP:-2}"
[[ "$KEEP" =~ ^[1-9][0-9]?$ ]] || { echo "KEEP must be 1 to 99" >&2; exit 1; }
root="chiakey/lexicon-v2"
r2() {
  local method="$1" path="$2"
  curl --fail --silent --show-error --aws-sigv4 "aws:amz:auto:s3" \
    --user "${R2_ACCESS_KEY_ID}:${R2_SECRET_ACCESS_KEY}" -X "$method" "${R2_S3_ENDPOINT}/${R2_BUCKET}${path}"
}
# only "no match" may pass; any other grep error must stop before a deletion
match() { grep "$@" || [[ $? -eq 1 ]]; }
has() { case $'\n'"$1"$'\n' in *$'\n'"$2"$'\n'*) return 0 ;; esac; return 1; }
listing="$(r2 GET "?list-type=2&prefix=$root/")"
# a partial listing could hide the newest versions
[[ "$listing" == *"<IsTruncated>false</IsTruncated>"* ]] || { echo "incomplete listing" >&2; exit 1; }
keys="$(tr '<' '\n' <<<"$listing" | sed -n 's|^Key>||p' | match -E "^$root/f[0-9]+/[0-9]{4}\.[0-9]{2}\.[0-9]+/[^/]+$")"
doomed=""
for f in $(cut -d/ -f3 <<<"$keys" | sort -u); do
  live="$(r2 GET "/$root/$f/manifest.json" | jq -er .version)"
  versions="$(grep "^$root/$f/" <<<"$keys" | cut -d/ -f4 | sort -uV)"
  # a pointer without its files means something is wrong; leave everything alone
  has "$versions" "$live" || { echo "$f points to $live, which is not on the CDN" >&2; exit 1; }
  keep="$live"
  newest="$(printf '%s\n' "$live" "$VERSION" | sort -V | tail -n 1)"
  if [[ " $FORMATS " == *" ${f#f} "* || "$newest" == "$live" ]]; then
    # the signature is uploaded last, so a version without one is a failed upload and not a usable spare
    complete="$(match -E "^$root/$f/[^/]+/manifest\.json\.sig$" <<<"$keys" | cut -d/ -f4 | sort -uV)"
    keep="$keep"$'\n'"$VERSION"$'\n'"$(tail -n "$KEEP" <<<"$complete")"
  fi
  for v in $versions; do
    if has "$keep" "$v"; then continue; fi
    doomed="$doomed"$'\n'"$(grep "^$root/$f/$v/" <<<"$keys")"
  done
done
# deletions start only after every pointer was read
while IFS= read -r key; do
  [[ -n "$key" ]] || continue
  r2 DELETE "/$key"
  echo "Deleted $key"
done <<<"$doomed"
