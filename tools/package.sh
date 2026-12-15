#!/usr/bin/env bash
# usage: tools/package.sh NAME VERSION OUT_DIR   -> a V2 package from out/NAME.db, manifest unsigned
# Needs the engine repo (ENGINE_REPO, default ../ChiaKey) for BigramStoreTool and the probe check.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
NAME="${1:?usage: $0 NAME VERSION OUT_DIR}"; VERSION="${2:?}"; OUT="${3:?}"
# "dev" makes a local package for Installer::installDev: unsigned, key_id "dev"
[[ "$VERSION" == dev || "$VERSION" =~ ^[0-9]{4}\.[0-9]{2}\.[0-9]+$ ]] || { echo "version must be YYYY.MM.N or dev" >&2; exit 1; }
ENGINE_REPO="${ENGINE_REPO:-$ROOT/../ChiaKey}"; SRC="$ENGINE_REPO/ChiaKey-Source"
DB="$ROOT/out/$NAME.db"; [ -f "$DB" ] || { echo "no $DB" >&2; exit 1; }
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
${CXX:-clang++} -std=c++17 -O2 -DOV_USE_SQLITE \
  -I"$SRC/Frameworks/HeaderShims" -I"$SRC/Frameworks/OpenVanilla/Headers" \
  -I"$SRC/Frameworks/PlainVanilla/Headers" -I"$SRC/Frameworks/Manjusri/Headers" \
  "$SRC/Frameworks/Manjusri/Tools/BigramStoreTool.cpp" -lsqlite3 -o "$T/bigram-store-tool"

rm -rf "$OUT"; mkdir -p "$OUT"
PAIRING_ID="$(od -An -N16 -tx1 /dev/urandom | tr -d ' \n')"
"$T/bigram-store-tool" build --lexicon "$DB" --out "$OUT/bigrams.ckb" --pairing-id "$PAIRING_ID"
cp "$DB" "$OUT/lexicon.db"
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
} | sqlite3 "$OUT/lexicon.db"
"$T/bigram-store-tool" verify --lexicon "$DB" --store "$OUT/bigrams.ckb"

# the probes must pass on the packaged files themselves before they go into the manifest
LP="$(awk -F'\t' '$1=="phrase_length_bonus"{print $2}' "$ROOT/sources/parameters.tsv")"
"$ENGINE_REPO/Scripts/eval-walker-goldset.sh" --gold "$ROOT/eval/package-probes.tsv" --lexicon "$OUT/lexicon.db" \
  --bigram-store "$OUT/bigrams.ckb" --length-prior "$LP" --mismatches "$T/probe-miss.tsv" > "$T/probe.log" 2>&1 \
  || { echo "probe run failed:" >&2; cat "$T/probe.log" >&2; exit 1; }
if grep -qv '^#' "$T/probe-miss.tsv"; then echo "probes fail:" >&2; cat "$T/probe-miss.tsv" >&2; exit 1; fi
"$ROOT/eval/behaviour/check.sh" "$OUT/lexicon.db" "$OUT/bigrams.ckb"

python3 - "$OUT" "$VERSION" "$ROOT" <<'P'
import sys, os, json, hashlib, datetime
out, version, root = sys.argv[1:4]
sys.path.insert(0, root + '/tools'); import bpmf
def entry(role, name):
    p = os.path.join(out, name)
    return {"role": role, "name": name, "size": os.path.getsize(p), "sha256": hashlib.sha256(open(p, 'rb').read()).hexdigest()}
probes = []
for l in open(root + '/eval/package-probes.tsv', encoding='utf-8'):
    if l.startswith('#'): continue
    q, e = l.split('\t')[:2]
    probes.append({"layout": "Standard", "keys": bpmf.standard_keys(q.replace(' ', '')), "expect": e})
# already-released betas read only 8-bit stores (header format 1); a 12-bit store belongs in format 3 only
ckb_format = int.from_bytes(open(os.path.join(out, 'bigrams.ckb'), 'rb').read(8)[4:8], 'little')
if ckb_format != 1:
    sys.exit("bigrams.ckb is store format %d (12-bit scores); a format 2 manifest needs store format 1" % ckb_format)
m = {"format": 2, "version": version,
     "published_at": datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
     "key_id": "dev" if version == "dev" else os.environ.get("KEY_ID", "2026a"),
     "files": [entry("lexicon-db", "lexicon.db"), entry("bigram-store", "bigrams.ckb")], "probes": probes}
open(os.path.join(out, 'manifest.json'), 'w', encoding='utf-8').write(json.dumps(m, ensure_ascii=False, indent=2) + '\n')
P
ls -l "$OUT"
