#!/usr/bin/env bash
# test-baseline.sh — a project's published baselines answer "is this copy the
# latest published version?" from the copy's bytes alone, and refuse a register
# or a signature that does not tie. ADR 0073.
#
#   ./tools/test-baseline.sh
#
# Keys are generated at runtime into a throwaway directory. Offline; git is used
# only to build a history for the append-only check.
set -euo pipefail

STANDARD_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BL=(python3 -I "$STANDARD_DIR/tools/baseline.py")
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1

PASS=0
FAIL=0
ok()  { PASS=$((PASS + 1)); echo "  ok    $1"; }
bad() { FAIL=$((FAIL + 1)); echo "  FAIL  $1"; [ -z "${2:-}" ] || echo "        $2"; }
run() { # <args...> → OUT, RC (run inside $P)
  set +e; OUT="$(cd "$P" && "${BL[@]}" "$@" 2>&1)"; RC=$?; set -e
}
expect() { # <want rc> <description> [grep pattern]
  if [ "$RC" = "$1" ] && { [ -z "${3:-}" ] || grep -q -- "$3" <<<"$OUT"; }; then ok "$2"
  else bad "$2" "exit $RC (wanted $1): $OUT"; fi
}

echo "baseline.py — a copy of a model says whether it is the version of record"

ssh-keygen -q -t ed25519 -N '' -C approver -f "$WORK/approver" >/dev/null
ssh-keygen -q -t ed25519 -N '' -C stranger -f "$WORK/stranger" >/dev/null

P="$WORK/project"
mkdir -p "$P/models/propulsion" "$P/baselines" "$P/changes"
cp "$STANDARD_DIR/templates/baselines-governed.json" "$P/baselines/governed.json"
printf 'approver@example.invalid namespaces="causeway-baseline" %s\n' \
  "$(cut -d' ' -f1-2 "$WORK/approver.pub")" > "$P/baselines/allowed-signers"
printf 'part def Engine;\n' > "$P/models/propulsion/engine.sysml"
printf 'part def Tank;\n'   > "$P/models/tank.sysml"
printf 'not governed\n'     > "$P/models/notes.txt"
printf -- '---\nmcr: "0001"\n---\n' > "$P/changes/MCR-0001-first.md"
git -C "$P" init -q
g() { git -C "$P" -c user.name=t -c user.email=t@example.invalid "$@"; }
g add -A; g commit -qm start

CUT=(cut --approver-name "Pat Doe" --approver-role "CCB chair" --principal approver@example.invalid)

# ── cut ─────────────────────────────────────────────────────────────────────
run "${CUT[@]}" B1 --date 2026-11-01
expect 2 "cut without a change record is a usage error" "change-record"
run "${CUT[@]}" B1 --date 2026-11-01 --change-record changes/MCR-0001-first.md
expect 0 "cut writes a manifest of the governed files" "2 files"
python3 - "$P" <<'EOF' && ok "the manifest lists governed files by path and sha256, not the .txt" || bad "manifest contents"
import hashlib, json, sys
p = sys.argv[1]
m = json.load(open(f"{p}/baselines/B1.json"))
paths = [f["path"] for f in m["files"]]
assert paths == ["models/propulsion/engine.sysml", "models/tank.sysml"], paths
assert m["files"][1]["sha256"] == hashlib.sha256(open(f"{p}/models/tank.sysml", "rb").read()).hexdigest()
assert m["supersedes"] is None and m["approver"]["principal"] == "approver@example.invalid"
EOF
grep -q '^B1 2026-11-01 sha256:[0-9a-f]\{64\} supersedes -$' "$P/baselines/PUBLISHED" \
  && ok "the register gains one line naming the manifest's digest" || bad "register line" "$(cat "$P/baselines/PUBLISHED")"
run "${CUT[@]}" B1 --change-record changes/MCR-0001-first.md
expect 1 "an ID already published cannot be cut again" "already published"

# ── unsigned, then signed ───────────────────────────────────────────────────
run check
expect 8 "check fails a published baseline with no signature" "no signature"
run sign B1 --key "$WORK/approver"
expect 0 "the approver signs the manifest"
run check
expect 0 "check passes once the signature verifies" "every signature verifies"

run verify models/tank.sysml
expect 0 "the copy in the tree is CURRENT" "CURRENT"
cp "$P/models/tank.sysml" "$WORK/emailed-copy.bin"
run verify "$WORK/emailed-copy.bin"
expect 0 "a renamed copy from outside the repo verifies by its bytes alone" "matches baseline B1"
printf 'part def Tank { attribute x; }\n' > "$WORK/my-edit.sysml"
run verify "$WORK/my-edit.sysml"
expect 7 "an edited copy is NOT A VERSION OF RECORD" "NOT A VERSION OF RECORD"

# ── a second baseline supersedes the first ──────────────────────────────────
cp "$P/models/tank.sysml" "$WORK/old-tank.sysml"
printf 'part def Tank { attribute capacity; }\n' > "$P/models/tank.sysml"
printf -- '---\nmcr: "0002"\n---\n' > "$P/changes/MCR-0002-capacity.md"
g add -A; g commit -qm "B1 and MCR-0002"
run "${CUT[@]}" B2 --supersedes none --date 2026-11-20 --change-record changes/MCR-0002-capacity.md
expect 1 "a new baseline must supersede the latest one" "supersedes the latest"
run "${CUT[@]}" B2 --date 2026-10-01 --change-record changes/MCR-0002-capacity.md
expect 1 "a new baseline cannot be dated before the latest" "before the latest"
run "${CUT[@]}" B2 --date 2026-11-20 --change-record changes/MCR-0002-capacity.md
expect 0 "the next baseline supersedes B1 automatically" "supersedes B1"
run sign B2 --key "$WORK/approver"
run verify "$WORK/old-tank.sysml"
expect 6 "the old copy is SUPERSEDED, and says by what" "SUPERSEDED by B2"
run verify models/propulsion/engine.sysml
expect 0 "an unchanged file carried into B2 is CURRENT" "matches baseline B2"
run verify --json models/tank.sysml "$WORK/old-tank.sysml" "$WORK/my-edit.sysml"
expect 7 "several copies: the worst answer sets the exit code"
python3 -c "import json,sys; d=json.loads(sys.argv[1]); assert [r['status'] for r in d['results']]==['CURRENT','SUPERSEDED','NOT A VERSION OF RECORD']" "$OUT" \
  && ok "--json reports each copy's status" || bad "--json statuses" "$OUT"
g add -A; g commit -qm B2
run check --base HEAD~1
expect 0 "a register that only grew passes the append-only check"

# ── tampering ───────────────────────────────────────────────────────────────
cp "$P/baselines/B2.json.sig" "$WORK/B2.sig.good"
rm "$P/baselines/B2.json.sig"
ssh-keygen -Y sign -q -f "$WORK/stranger" -n causeway-baseline "$P/baselines/B2.json"
run check
expect 8 "a signature from a key not in allowed-signers fails" "does not verify"
run verify models/tank.sysml
expect 8 "verify will not call a copy CURRENT when its baseline's signature fails" "UNVERIFIED"
cp "$WORK/B2.sig.good" "$P/baselines/B2.json.sig"

cp "$P/baselines/B2.json" "$WORK/B2.json.good"
sed -i 's/"CCB chair"/"CCB member"/' "$P/baselines/B2.json"
run check
expect 8 "an edited manifest no longer matches the register's digest" "digest differs"
cp "$WORK/B2.json.good" "$P/baselines/B2.json"

cp "$P/baselines/PUBLISHED" "$WORK/PUBLISHED.good"
sed -i '/^B1 /d' "$P/baselines/PUBLISHED"
run check --base HEAD
expect 8 "removing a published line fails, against the base and on its own" "edited, not appended"
cp "$WORK/PUBLISHED.good" "$P/baselines/PUBLISHED"

rm "$P/changes/MCR-0001-first.md"
run check
expect 8 "a baseline whose change record left the repository fails" "not in the repository"
g checkout -q -- changes/MCR-0001-first.md

mv "$P/baselines/allowed-signers" "$WORK/allowed-signers"
run check
expect 5 "with no allowed-signers the register is checked and signatures are reported unchecked" "signature not checked"
run verify models/tank.sysml
expect 5 "verify still answers CURRENT, and says the signature was not checked" "signature not checked"
mv "$WORK/allowed-signers" "$P/baselines/allowed-signers"

printf '{"schema":"causeway-baseline/1"}\n' > "$P/baselines/DRAFT.json"
run check
expect 0 "a manifest not in PUBLISHED is a draft, noted and not failed" "draft"
rm "$P/baselines/DRAFT.json"

# reproduce: a derived output rebuilds byte for byte from what is committed (ADR 0077).
run reproduce
expect 0 "with no derived outputs declared, reproduce has nothing to do" "no derived outputs"
mkdir -p "$P/scripts" "$P/exports"
cat > "$P/scripts/export.py" <<'PY'
import sys
from pathlib import Path
src = Path("models/tank.sysml").read_bytes()
Path("exports/tank.txt").write_bytes(b"EXPORT\n" + src + (sys.argv[1].encode() if len(sys.argv) > 1 else b""))
PY
(cd "$P" && python3 scripts/export.py)
cp "$P/baselines/governed.json" "$WORK/governed.json.bak"
python3 - "$P/baselines/governed.json" <<'PY'
import json, sys
p = sys.argv[1]; g = json.load(open(p))
g["derived"] = [{"output": "exports/tank.txt", "command": ["python3", "scripts/export.py"],
                 "inputs": ["models/tank.sysml"]}]
json.dump(g, open(p, "w"), indent=2)
PY
run reproduce
expect 0 "a derived output that rebuilds byte for byte reproduces" "reproduced"
printf 'hand-edited\n' >> "$P/exports/tank.txt"; cp "$P/exports/tank.txt" "$WORK/edited"
run reproduce
expect 8 "a derived output edited by hand does not reproduce" "differs"
cmp -s "$P/exports/tank.txt" "$WORK/edited" && ok "reproduce puts the committed bytes back afterwards" \
  || bad "reproduce restores the output" "the committed file changed"
(cd "$P" && python3 scripts/export.py)
sed -i 's/"scripts\/export.py"/"scripts\/missing.py"/' "$P/baselines/governed.json"
run reproduce
expect 8 "a derived output whose command fails does not reproduce" "command-failed"
python3 - "$P/baselines/governed.json" <<'PY'
import json, sys
p = sys.argv[1]; g = json.load(open(p))
g["derived"][0]["command"] = "python3 scripts/export.py"
json.dump(g, open(p, "w"), indent=2)
PY
run reproduce
expect 1 "a command written as a shell string is refused" "list of arguments"
cp "$WORK/governed.json.bak" "$P/baselines/governed.json"

echo ""
echo "$PASS passed, $FAIL failed"
[ "$FAIL" -eq 0 ]
