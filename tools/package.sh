#!/usr/bin/env bash
# usage: tools/package.sh NAME VERSION OUT_DIR   -> V2 packages from out/NAME.db, manifests unsigned
# OUT_DIR/f2 is the format 2 package. When build.sh wrote out/NAME-chars.tsv and out/NAME-trigrams.tsv,
# OUT_DIR/f3 is the format 3 one: the same lexicon.db and bigrams.ckb plus chars.ckc and trigrams.ckt.
# CONTEXT=off leaves format 3 out; CONTEXT=on fails without it.
# An engine that writes 12-bit bigram stores (store format 2) makes format 3 only: the released betas
# read format 2 packages with 8-bit stores alone, so format 2 stays at the last release that had one.
# Needs the engine repo (ENGINE_REPO, default ../ChiaKey) for the store tools and the probe check.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
NAME="${1:?usage: $0 NAME VERSION OUT_DIR}"; VERSION="${2:?}"; OUT="${3:?}"
# "dev" makes a local package for Installer::installDev: unsigned, key_id "dev"
[[ "$VERSION" == dev || "$VERSION" =~ ^[0-9]{4}\.[0-9]{2}\.[0-9]+$ ]] || { echo "version must be YYYY.MM.N or dev" >&2; exit 1; }
ENGINE_REPO="${ENGINE_REPO:-$ROOT/../ChiaKey}"; SRC="$ENGINE_REPO/ChiaKey-Source"
DB="$ROOT/out/$NAME.db"; [ -f "$DB" ] || { echo "no $DB" >&2; exit 1; }
CHARS="$ROOT/out/$NAME-chars.tsv"; TRIGRAMS="$ROOT/out/$NAME-trigrams.tsv"
case "${CONTEXT:-auto}" in
  off) F3=0 ;;
  auto) if [ -f "$CHARS" ] && [ -f "$TRIGRAMS" ]; then F3=1; else F3=0; fi ;;
  on) F3=1 ;;
  *) echo "CONTEXT must be auto, on or off" >&2; exit 1 ;;
esac
if [ "$F3" = 1 ]; then
  for f in "$CHARS" "$TRIGRAMS"; do
    [ -s "$f" ] || { echo "format 3 needs $f (build.sh writes it from tri-*.tsv counts)" >&2; exit 1; }
  done
  [ -f "$SRC/Frameworks/Manjusri/Tools/ContextStoreTool.cpp" ] \
    || { echo "the engine at $ENGINE_REPO has no ContextStoreTool; format 3 needs a newer engine.lock" >&2; exit 1; }
fi
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
tool() {
  ${CXX:-clang++} -std=c++17 -O2 -DOV_USE_SQLITE \
    -I"$SRC/Frameworks/HeaderShims" -I"$SRC/Frameworks/OpenVanilla/Headers" \
    -I"$SRC/Frameworks/PlainVanilla/Headers" -I"$SRC/Frameworks/Manjusri/Headers" \
    "$SRC/Frameworks/Manjusri/Tools/$1.cpp" -lsqlite3 -o "$T/$1"
}
tool BigramStoreTool
[ "$F3" = 1 ] && tool ContextStoreTool

rm -rf "$OUT"; P="$OUT/f2"; mkdir -p "$P"
PAIRING_ID="$(od -An -N16 -tx1 /dev/urandom | tr -d ' \n')"
"$T/BigramStoreTool" build --lexicon "$DB" --out "$P/bigrams.ckb" --pairing-id "$PAIRING_ID"
cp "$DB" "$P/lexicon.db"
{
  echo "DROP TABLE IF EXISTS bigrams;"
  echo "DROP TABLE IF EXISTS parameters;"
  echo "CREATE TABLE parameters (key TEXT PRIMARY KEY, value TEXT NOT NULL);"
  grep -v '^#' "$ROOT/sources/parameters.tsv" | while IFS=$'\t' read -r k v; do
    [[ "$k" =~ ^[a-z_]+$ && "$v" =~ ^-?[0-9]+(\.[0-9]+)?$ ]] || { echo "bad parameter: $k" >&2; exit 1; }
    echo "INSERT INTO parameters VALUES('$k', '$v');"
  done
  echo "DELETE FROM chiaki_db_metadata WHERE key IN ('schema_version', 'pairing_id', 'bigram_count', 'version');"
  echo "INSERT INTO chiaki_db_metadata VALUES('schema_version', '2');"
  echo "INSERT INTO chiaki_db_metadata VALUES('pairing_id', '$PAIRING_ID');"
  echo "INSERT INTO chiaki_db_metadata VALUES('version', '$VERSION');"
  echo "VACUUM;"
} | sqlite3 "$P/lexicon.db"
"$T/BigramStoreTool" verify --lexicon "$DB" --store "$P/bigrams.ckb"
STORE_FORMAT="$(python3 -c 'import sys; print(int.from_bytes(open(sys.argv[1], "rb").read(8)[4:8], "little"))' "$P/bigrams.ckb")"
if [ "$STORE_FORMAT" != 1 ]; then
  [ "$F3" = 1 ] || { echo "bigrams.ckb is store format $STORE_FORMAT (12-bit scores), which only format 3 may carry; format 3 needs $CHARS and $TRIGRAMS" >&2; exit 1; }
fi

if [ "$F3" = 1 ]; then
  mkdir -p "$OUT/f3"
  cp "$P/lexicon.db" "$P/bigrams.ckb" "$OUT/f3/"
  "$T/ContextStoreTool" chars --in "$CHARS" --out "$OUT/f3/chars.ckc" --pairing-id "$PAIRING_ID"
  "$T/ContextStoreTool" trigrams --in "$TRIGRAMS" --out "$OUT/f3/trigrams.ckt" --pairing-id "$PAIRING_ID"
  "$T/ContextStoreTool" verify --store "$OUT/f3/chars.ckc" --in "$CHARS" --pairing-id "$PAIRING_ID"
  "$T/ContextStoreTool" verify --store "$OUT/f3/trigrams.ckt" --in "$TRIGRAMS" --pairing-id "$PAIRING_ID"
fi
[ "$STORE_FORMAT" = 1 ] || rm -rf "$P"

# The probes must pass on the packaged files themselves before they go into the manifest. Format 3
# adds the probes in eval/package-probes-f3.tsv; the walker finds the stores next to lexicon.db.
LP="$(awk -F'\t' '$1=="phrase_length_bonus"{print $2}' "$ROOT/sources/parameters.tsv")"
for F in 2 3; do
  [ -d "$OUT/f$F" ] || continue
  probes=("$ROOT/eval/package-probes.tsv")
  [ "$F" = 3 ] && probes+=("$ROOT/eval/package-probes-f3.tsv")
  cat "${probes[@]}" > "$T/probes-f$F.tsv"
  "$ENGINE_REPO/Scripts/eval-walker-goldset.sh" --gold "$T/probes-f$F.tsv" --lexicon "$OUT/f$F/lexicon.db" \
    --bigram-store "$OUT/f$F/bigrams.ckb" --length-prior "$LP" --mismatches "$T/probe-miss.tsv" > "$T/probe.log" 2>&1 \
    || { echo "probe run failed:" >&2; cat "$T/probe.log" >&2; exit 1; }
  if [ "$F" = 3 ] && ! grep -q "chars.ckc in use; trigrams.ckt in use" "$T/probe.log"; then
    echo "format 3 probes ran without the stores:" >&2; cat "$T/probe.log" >&2; exit 1
  fi
  if grep -qv '^#' "$T/probe-miss.tsv"; then echo "format $F probes fail:" >&2; cat "$T/probe-miss.tsv" >&2; exit 1; fi
  "$ROOT/eval/behaviour/check.sh" "$OUT/f$F/lexicon.db" "$OUT/f$F/bigrams.ckb"

  python3 - "$OUT/f$F" "$VERSION" "$ROOT" "$F" "${probes[@]}" <<'P'
import sys, os, json, hashlib, datetime
out, version, root, fmt = sys.argv[1:5]; fmt = int(fmt)
sys.path.insert(0, root + '/tools'); import bpmf
def entry(role, name):
    p = os.path.join(out, name)
    return {"role": role, "name": name, "size": os.path.getsize(p), "sha256": hashlib.sha256(open(p, 'rb').read()).hexdigest()}
probes = []
for path in sys.argv[5:]:
    for l in open(path, encoding='utf-8'):
        if l.startswith('#'): continue
        q, e = l.split('\t')[:2]
        probes.append({"layout": "Standard", "keys": bpmf.standard_keys(q.replace(' ', '')), "expect": e})
# already-released betas read only 8-bit stores (header format 1)
store_format = int.from_bytes(open(os.path.join(out, 'bigrams.ckb'), 'rb').read(8)[4:8], 'little')
if fmt == 2 and store_format != 1:
    sys.exit("bigrams.ckb is store format %d (12-bit scores); a format 2 manifest needs store format 1" % store_format)
files = [entry("lexicon-db", "lexicon.db"), entry("bigram-store", "bigrams.ckb")]
if fmt >= 3: files += [entry("char-pair-store", "chars.ckc"), entry("trigram-store", "trigrams.ckt")]
m = {"format": fmt, "version": version,
     "published_at": datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
     "key_id": "dev" if version == "dev" else os.environ.get("KEY_ID", "2026a"),
     "files": files, "probes": probes}
open(os.path.join(out, 'manifest.json'), 'w', encoding='utf-8').write(json.dumps(m, ensure_ascii=False, indent=2) + '\n')
P
done
ls -l "$OUT"/f*
