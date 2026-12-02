#!/usr/bin/env bash
# test-evaluate.sh — the reference evaluator matches every conformance fixture,
# counts spine coverage the way the spine defines it, and never reports a check it
# cannot run as anything but unsupported. ADR 0063.
#
#   ./tools/test-evaluate.sh
#
# Two halves. The conformance fixtures are the standard's own arbiter, so the
# first assertion is that all of them match. The rest run against a synthetic
# C3 project (G0 or G2 by tier) built here, so each closure count is known in
# advance from the spine table rather than read back from the tool. Offline.
set -euo pipefail

STANDARD_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
EVAL=(python3 -I "$STANDARD_DIR/tools/evaluate.py" --standard "$STANDARD_DIR")

PASS=0
FAIL=0
ok()  { PASS=$((PASS + 1)); echo "  ok    $1"; }
bad() { FAIL=$((FAIL + 1)); echo "  FAIL  $1"; [ -z "${2:-}" ] || echo "        $2"; }
jq_() { python3 -c "import json,sys; d=json.load(open(sys.argv[1])); print(eval(sys.argv[2]))" "$@"; }

echo "evaluate.py — a slice of the gate, honestly labelled"

if out="$("${EVAL[@]}" --conform 2>&1)"; then
  ok "every conformance fixture matches expectations.json"
else
  bad "every conformance fixture matches expectations.json" "$(echo "$out" | grep -A3 FAIL | head -12)"
fi

# The spine's own numbers, derived independently of evaluate.py.
SPINE="$STANDARD_DIR/skills/decision-spine/reference/spine.md"
read -r N_SHORT N_ONEWAY <<<"$(python3 - "$SPINE" <<'PY'
import re, sys
t = open(sys.argv[1], encoding="utf-8").read().split("## SA-1 · ", 1)[1].split("## The one-way doors", 1)[0]
rows = re.findall(r"^\|\s*SA-\d+\.\d+\s*(?:†\s*)?\|[^|]*\|[^|]*\|\s*([YN])\s*\|\s*(C1(?:[–-]C[23])?)\s*\|", t, re.M)
print(sum(1 for _, a in rows if a in ("C1–C3", "C1-C3")), sum(1 for y, _ in rows if y == "Y"))
PY
)"

P="$WORK/project"; mkdir -p "$P/decisions"
cat > "$P/system.json" <<'JSON'
{ "tier": "operational", "criticality_class": "C3", "composition-state": "wrapped",
  "spine": { "closed_against": "0.8" } }
JSON
printf 'version=3.0.0\nreleased=2026-11-01\n' > "$P/.causeway-lock"
cat > "$P/decisions/0001-run-on-the-fabric.md" <<'MD'
---
adr: "0001"
title: Run on the accredited fabric
status: Accepted
date: 2026-11-02
spine_rows: [SA-1.1, SA-4.1]
forces: [GR-1]
---
Runs where GR-1 says.
MD
cat > "$P/decisions/0002-waive-sa-1-11.md" <<'MD'
---
adr: "0002"
title: Waive SA-1.11
status: Waived
date: 2026-11-02
spine_rows: [SA-1.11]
waiver:
  expires: 2027-01-01
  accepted_by:
    name: Dana Reyes
    role: ISSM
---
Not now.
MD
cat > "$P/decisions/0003-still-proposed.md" <<'MD'
---
adr: "0003"
title: Not accepted yet
status: Proposed
date: 2026-11-02
spine_rows: [SA-2.1]
---
Proposed closes nothing.
MD

"${EVAL[@]}" "$P" --date 2026-11-17 --json > "$WORK/r.json" || true
[ "$(jq_ "$WORK/r.json" 'd["profile"]')" = G0 ] \
  && ok "the profile is derived from tier and class (operational · C3 → G0)" \
  || bad "the profile is derived from tier and class" "$(jq_ "$WORK/r.json" 'd.get("profile")')"

sf="$(jq_ "$WORK/r.json" 'd["checks"]["shortform-closure"]["evidence"]')"
want_scope="$N_SHORT"
python3 - "$WORK/r.json" "$N_SHORT" <<'PY' && ok "short form: in scope from the spine table, Accepted closes, Waived is waived, Proposed is open" || bad "short-form closure counts" "$sf"
import json, sys
ev = json.load(open(sys.argv[1]))["checks"]["shortform-closure"]["evidence"]
assert ev["rows_in_scope"] == int(sys.argv[2]), ev
assert ev["rows_closed"] == 2, ev                      # SA-1.1 and SA-4.1
assert ev["rows_waived"] == ["SA-1.11"], ev
assert "SA-2.1" in ev["open_rows"] and "SA-1.1" not in ev["open_rows"], ev
assert len(ev["open_rows"]) == int(sys.argv[2]) - 3, ev
PY

[ "$(jq_ "$WORK/r.json" 'd["checks"]["oneway-closure"]["evidence"]["rows_in_scope"]')" = "$N_ONEWAY" ] \
  && ok "one-way closure scopes every one-way row ($N_ONEWAY)" \
  || bad "one-way closure scopes every one-way row" "$(jq_ "$WORK/r.json" 'd["checks"]["oneway-closure"]["evidence"]')"

[ "$(jq_ "$WORK/r.json" 'd["checks"]["shortform-closure"]["verdict"]')" = fail ] \
  && [ "$(jq_ "$WORK/r.json" 'd["checks"]["oneway-closure"]["verdict"]')" = advisory ] \
  && [ "$(jq_ "$WORK/r.json" 'd["checks"]["class-scoped-closure"]["verdict"]')" = not_run ] \
  && ok "the profile cell decides the verdict: block → fail, warn → advisory, skip → not_run" \
  || bad "the profile cell decides the verdict" "$(jq_ "$WORK/r.json" '{k: v["verdict"] for k, v in d["checks"].items()}')"

bad_v="$(jq_ "$WORK/r.json" '[k for k, v in d["checks"].items() if k not in ("standard-currency","named-approvers","dependency-provenance","composition-state","install-scripts","shortform-closure","oneway-closure","class-scoped-closure","secrets-scan","waiver-expiry","waiver-horizon-60d","as-built-notification","adoption-horizon-60d","dr-plan-of-record","ao-signature-sa510") and v["verdict"] not in ("unsupported","not_run")]')"
[ "$bad_v" = "[]" ] \
  && ok "a check this file does not implement is unsupported or not run, never pass" \
  || bad "a check this file does not implement is unsupported or not run, never pass" "$bad_v"

[ "$(jq_ "$WORK/r.json" 'd["exit_code"]')" = 4 ] \
  && ok "a blocking check it cannot run makes the run exit 4, as gate-configuration §8 says" \
  || bad "a blocking check it cannot run makes the run exit 4" "$(jq_ "$WORK/r.json" 'd["exit_code"]')"

"${EVAL[@]}" "$P" --date 2026-11-17 --advisory >/dev/null \
  && ok "--advisory reports the same and exits 0, for a warn cycle in CI" \
  || bad "--advisory reports the same and exits 0"

"${EVAL[@]}" "$P" --date 2026-11-17 --coverage > "$WORK/cov.txt"
grep -q "shortform-closure.*2/$N_SHORT closed, 1 waived" "$WORK/cov.txt" \
  && ok "--coverage prints closed/in-scope per closure check" \
  || bad "--coverage prints closed/in-scope per closure check" "$(cat "$WORK/cov.txt")"

# An expired waiver is an open row and exit 2 where the check blocks.
sed -i 's/expires: 2027-01-01/expires: 2026-11-01/' "$P/decisions/0002-waive-sa-1-11.md"
"${EVAL[@]}" "$P" --date 2026-11-17 --json > "$WORK/r2.json" || true
python3 - "$WORK/r2.json" <<'PY' && ok "an expired waiver reopens its row and is reported as one" || bad "an expired waiver reopens its row"
import json, sys
ev = json.load(open(sys.argv[1]))["checks"]["shortform-closure"]["evidence"]
assert "SA-1.11" in ev["open_rows"] and ev.get("expired_waivers") == ["SA-1.11"], ev
PY

# ── The adoption horizon (gate-configuration.md §4; ADR 0071) ──────────────
# A C3 system that closed against 0.4 owes SA-5.14 (added 0.5, released
# 2026-08-05, one-way: 180 days → 2027-02-01) and SA-5.16 (added 0.6, released
# 2026-08-08, one-way → 2027-02-04). SA-5.15 applies only at C1–C2, so a C3
# system does not owe it at all.
sed -i 's/"closed_against": "0.8"/"closed_against": "0.4"/' "$P/system.json"
sed -i 's/expires: 2026-11-01/expires: 2027-06-01/' "$P/decisions/0002-waive-sa-1-11.md"
"${EVAL[@]}" "$P" --date 2026-11-17 --json > "$WORK/r3.json" || true
python3 - "$WORK/r3.json" <<'PY' && ok "rows a later spine added sit in adoption with their deadlines, not in open_rows" || bad "rows in adoption" "$(jq_ "$WORK/r3.json" 'd["checks"]["shortform-closure"]["evidence"]')"
import json, sys
ev = json.load(open(sys.argv[1]))["checks"]["shortform-closure"]["evidence"]
assert ev["rows_in_adoption"] == ["SA-5.14", "SA-5.16"], ev
assert ev["adoption_deadlines"] == {"SA-5.14": "2027-02-01", "SA-5.16": "2027-02-04"}, ev
assert "SA-5.14" not in ev["open_rows"] and "SA-5.16" not in ev["open_rows"], ev
PY

for d in "2026-12-02:pass:" "2026-12-03:fail:SA-5.14" "2027-01-01:fail:SA-5.14,SA-5.16" "2027-02-02:fail:SA-5.16"; do
  IFS=: read -r on want rows <<<"$d"
  "${EVAL[@]}" "$P" --date "$on" --json > "$WORK/ah.json" || true
  got="$(jq_ "$WORK/ah.json" '",".join(d["checks"]["adoption-horizon-60d"]["evidence"]["expiring_rows"])')"
  out="$(jq_ "$WORK/ah.json" 'd["checks"]["adoption-horizon-60d"]["verdict"]')"
  [ "$want" = pass ] && want_v=pass || want_v=advisory
  [ "$got" = "$rows" ] && [ "$out" = "$want_v" ] \
    && ok "adoption-horizon-60d on $on: expiring [${rows}] (60 days is inside the window, 61 is not)" \
    || bad "adoption-horizon-60d on $on" "verdict $out, expiring [$got], expected [$rows]"
done

# Close every short-form row except the two in adoption: the check still finds
# them, but the modifier keeps it from blocking until the deadline passes.
ALL_SHORT="$(python3 - "$SPINE" <<'PY'
import re, sys
t = open(sys.argv[1], encoding="utf-8").read().split("## SA-1 · ", 1)[1].split("## The one-way doors", 1)[0]
rows = re.findall(r"^\|\s*(SA-\d+\.\d+)\s*(?:†\s*)?\|[^|]*\|[^|]*\|\s*[YN]\s*\|\s*(C1(?:[–-]C[23])?)\s*\|", t, re.M)
print(", ".join(r for r, a in rows if a in ("C1–C3", "C1-C3") and r not in ("SA-5.14", "SA-5.16")))
PY
)"
cat > "$P/decisions/0004-close-the-short-form.md" <<MD
---
adr: "0004"
title: Close the short form
status: Accepted
date: 2026-11-02
spine_rows: [$ALL_SHORT]
approver:
  name: Dana Reyes
  role: AO
---
Closed.
MD
"${EVAL[@]}" "$P" --date 2026-11-17 --json > "$WORK/r4.json" || true
[ "$(jq_ "$WORK/r4.json" 'd["checks"]["shortform-closure"]["verdict"]')" = advisory ] \
  && [ "$(jq_ "$WORK/r4.json" 'd["checks"]["shortform-closure"]["cell"]')" = warn ] \
  && ok "only rows inside their horizon left open: the block cell is downgraded to warn (advisory)" \
  || bad "the adoption-horizon modifier downgrades block to warn" "$(jq_ "$WORK/r4.json" 'd["checks"]["shortform-closure"]')"
"${EVAL[@]}" "$P" --date 2027-03-01 --json > "$WORK/r5.json" || true
[ "$(jq_ "$WORK/r5.json" 'd["checks"]["shortform-closure"]["verdict"]')" = fail ] \
  && [ "$(jq_ "$WORK/r5.json" 'd["checks"]["shortform-closure"]["evidence"]["open_rows"]')" = "['SA-5.14', 'SA-5.16']" ] \
  && ok "past the horizon the same rows are ordinary open rows and block again" \
  || bad "past the horizon the rows block" "$(jq_ "$WORK/r5.json" 'd["checks"]["shortform-closure"]')"
rm "$P/decisions/0004-close-the-short-form.md"

sed -i 's/"closed_against": "0.4"/"closed_against": "0.2"/' "$P/system.json"
"${EVAL[@]}" "$P" --date 2026-11-17 --json > "$WORK/r6.json" || true
python3 - "$WORK/r6.json" <<'PY' && ok "a closed_against the spine history cannot resolve is unsupported, not guessed, and still counted" || bad "an unresolvable closed_against is unsupported"
import json, sys
c = json.load(open(sys.argv[1]))["checks"]
assert c["shortform-closure"]["verdict"] == "unsupported" and "spine_history" in c["shortform-closure"]["evidence"]["reason"], c["shortform-closure"]
assert c["shortform-closure"]["evidence"]["rows_closed"] == 2, c["shortform-closure"]
assert c["adoption-horizon-60d"]["verdict"] == "unsupported", c["adoption-horizon-60d"]
PY
sed -i 's/"closed_against": "0.2"/"closed_against": "0.8"/' "$P/system.json"

# ── Waivers and exclusions ──────────────────────────────────────────────────
wv() { "${EVAL[@]}" "$P" --date "$1" --json > "$WORK/w.json" || true; }
wv 2027-06-01
[ "$(jq_ "$WORK/w.json" 'd["checks"]["waiver-expiry"]["verdict"]')" = pass ] \
  && [ "$(jq_ "$WORK/w.json" 'd["checks"]["waiver-horizon-60d"]["verdict"]')" = advisory ] \
  && ok "a waiver expiring today still holds, and is inside the 60-day horizon" \
  || bad "a waiver on its expiry date" "$(jq_ "$WORK/w.json" '{k: d["checks"][k] for k in ("waiver-expiry","waiver-horizon-60d")}')"
wv 2027-04-02
[ "$(jq_ "$WORK/w.json" 'd["checks"]["waiver-horizon-60d"]["evidence"]["waivers_expiring_60d"]')" = 1 ] \
  && ok "a waiver exactly 60 days out is expiring" || bad "60 days out" "$(jq_ "$WORK/w.json" 'd["checks"]["waiver-horizon-60d"]')"
wv 2027-04-01
[ "$(jq_ "$WORK/w.json" 'd["checks"]["waiver-horizon-60d"]["verdict"]')" = pass ] \
  && ok "61 days out is not" || bad "61 days out" "$(jq_ "$WORK/w.json" 'd["checks"]["waiver-horizon-60d"]')"
wv 2027-06-02
[ "$(jq_ "$WORK/w.json" 'd["checks"]["waiver-expiry"]["verdict"]')" = fail ] \
  && [ "$(jq_ "$WORK/w.json" 'd["checks"]["waiver-expiry"]["evidence"]["expired_ids"]')" = "['ADR 0002']" ] \
  && [ "$(jq_ "$WORK/w.json" 'd["exit_code"]')" = 4 ] \
  && ok "the day after, waiver-expiry fails and names the waiver" \
  || bad "an expired waiver fails waiver-expiry" "$(jq_ "$WORK/w.json" 'd["checks"]["waiver-expiry"]')"
"${EVAL[@]}" "$P" --date 2027-06-02 --json --advisory > /dev/null || bad "--advisory exits 0 with an expired waiver"

cat > "$P/ato-gate.json" <<'JSON'
{ "spine": { "waiver_horizon_days": 30 },
  "exclusions": [ { "check": "standard-currency", "reason": "air-gapped train", "expires": "2026-11-16" },
                  { "check": "tests-with-source", "reason": "no expiry written" } ] }
JSON
wv 2026-11-17
python3 - "$WORK/w.json" <<'PY' && ok "ato-gate.json: an expired exclusion and one with no expiry both fail; its horizon overrides 60" || bad "ato-gate.json exclusions" "$(jq_ "$WORK/w.json" '{k: d["checks"][k] for k in ("waiver-expiry","waiver-horizon-60d")}')"
import json, sys
c = json.load(open(sys.argv[1]))["checks"]
ev = c["waiver-expiry"]["evidence"]
assert c["waiver-expiry"]["verdict"] == "fail" and ev["exclusions_expired"] == 2 and ev["waivers_expired"] == 0, ev
assert "no valid expiry" in ev["reason"], ev
assert c["waiver-horizon-60d"]["evidence"]["horizon_days"] == 30, c["waiver-horizon-60d"]
PY
echo '{ "spine": { "waiver_horizon_days": "sixty" } }' > "$P/ato-gate.json"
wv 2026-11-17
[ "$(jq_ "$WORK/w.json" 'd["checks"]["waiver-horizon-60d"]["verdict"]')" = error ] \
  && ok "a horizon that is not a whole number of days is a configuration error" \
  || bad "a bad horizon is an error" "$(jq_ "$WORK/w.json" 'd["checks"]["waiver-horizon-60d"]')"
echo 'not json' > "$P/ato-gate.json"
"${EVAL[@]}" "$P" --date 2026-11-17 >/dev/null 2>&1 && rc=0 || rc=$?
[ "$rc" = 4 ] && ok "an ato-gate.json that is not JSON is a configuration error, exit 4" || bad "unreadable ato-gate.json" "exit $rc"
rm "$P/ato-gate.json"

# ── as-built-notification ──────────────────────────────────────────────────
cat > "$P/decisions/0005-as-built.md" <<'MD'
---
adr: "0005"
title: SA-5.16 as built
status: Accepted
date: 2026-11-02
spine_rows: [SA-5.16]
as_built:
  answer: Case notes went to a hosted model unredacted.
  exposure: true
  notified:
    name: Dana Reyes
    role:
    date: 2026-11-03
---
As built.
MD
wv 2026-11-17
[ "$(jq_ "$WORK/w.json" 'd["checks"]["as-built-notification"]["verdict"]')" = fail ] \
  && [ "$(jq_ "$WORK/w.json" 'd["checks"]["as-built-notification"]["evidence"]["missing_notification_adrs"]')" = "['0005']" ] \
  && ok "a declared exposure whose notified block lacks a role blocks" \
  || bad "an incomplete notified block" "$(jq_ "$WORK/w.json" 'd["checks"]["as-built-notification"]')"
sed -i 's/^    role:$/    role: ISSM/' "$P/decisions/0005-as-built.md"
wv 2026-11-17
[ "$(jq_ "$WORK/w.json" 'd["checks"]["as-built-notification"]["verdict"]')" = pass ] \
  && ok "name, role and date: notified, and the check passes (it cannot verify the conversation)" \
  || bad "a complete notified block" "$(jq_ "$WORK/w.json" 'd["checks"]["as-built-notification"]')"
rm "$P/decisions/0005-as-built.md"

# ── G2 checks: dr-plan-of-record and ao-signature-sa510 ─────────────────────
sed -i 's/"tier": "operational"/"tier": "core"/' "$P/system.json"      # core · C3 → G2
wv 2026-11-17
[ "$(jq_ "$WORK/w.json" 'd["checks"]["dr-plan-of-record"]["verdict"]')" = fail ] \
  && [ "$(jq_ "$WORK/w.json" 'd["checks"]["ao-signature-sa510"]["verdict"]')" = not_applicable ] \
  && ok "at G2: no SA-7.4 ADR blocks; no SA-5.10 ADR leaves the signature check nothing to read" \
  || bad "G2 with neither ADR" "$(jq_ "$WORK/w.json" '{k: d["checks"][k] for k in ("dr-plan-of-record","ao-signature-sa510")}')"
cat > "$P/decisions/0006-dr.md" <<'MD'
---
adr: "0006"
title: Restore from backups
status: Accepted
date: 2026-11-02
spine_rows: [SA-7.4]
---
We will rebuild if we have to.
MD
wv 2026-11-17
[ "$(jq_ "$WORK/w.json" 'd["checks"]["dr-plan-of-record"]["verdict"]')" = fail ] \
  && ok "an SA-7.4 ADR that names no posture is not a plan of record" \
  || bad "an SA-7.4 ADR with no posture" "$(jq_ "$WORK/w.json" 'd["checks"]["dr-plan-of-record"]')"
echo "Posture: backup and restore, nightly, tested quarterly." >> "$P/decisions/0006-dr.md"
wv 2026-11-17
[ "$(jq_ "$WORK/w.json" 'd["checks"]["dr-plan-of-record"]["evidence"]["posture"]')" = backup-restore ] \
  && [ "$(jq_ "$WORK/w.json" 'd["checks"]["dr-plan-of-record"]["verdict"]')" = pass ] \
  && ok "naming backup-restore, active-passive or active-active passes, posture recorded" \
  || bad "an SA-7.4 ADR naming its posture" "$(jq_ "$WORK/w.json" 'd["checks"]["dr-plan-of-record"]')"

cat > "$P/decisions/0007-boundary.md" <<'MD'
---
adr: "0007"
title: Draw the authorization boundary at the enclave edge
status: Accepted
date: 2026-11-02
spine_rows: [SA-5.10]
approver:
  name: Pat Okafor
  role: AO
---
Inside: the service and its store.
MD
wv 2026-11-17
[ "$(jq_ "$WORK/w.json" 'd["checks"]["ao-signature-sa510"]["verdict"]')" = advisory ] \
  && ok "an AO named but no approver.signed date is not a signature (warn at G2)" \
  || bad "an unsigned SA-5.10" "$(jq_ "$WORK/w.json" 'd["checks"]["ao-signature-sa510"]')"
sed -i 's/^  role: AO$/  role: AO\n  signed: 2026-11-05/' "$P/decisions/0007-boundary.md"
wv 2026-11-17
[ "$(jq_ "$WORK/w.json" 'd["checks"]["ao-signature-sa510"]["verdict"]')" = pass ] \
  && [ "$(jq_ "$WORK/w.json" 'd["checks"]["ao-signature-sa510"]["evidence"]["signed"]')" = 2026-11-05 ] \
  && ok "name, role AO and a signed date: signed" \
  || bad "a signed SA-5.10" "$(jq_ "$WORK/w.json" 'd["checks"]["ao-signature-sa510"]')"
wv 2026-11-04
[ "$(jq_ "$WORK/w.json" 'd["checks"]["ao-signature-sa510"]["verdict"]')" = advisory ] \
  && ok "a signature dated after the evaluation date is not one yet" \
  || bad "a future signature" "$(jq_ "$WORK/w.json" 'd["checks"]["ao-signature-sa510"]')"
echo '{ "named_approvers": { "SA-5.10": { "name": "Lee Marsh", "role": "AO" } } }' > "$P/ato-gate.json"
wv 2026-11-17
[ "$(jq_ "$WORK/w.json" 'd["checks"]["ao-signature-sa510"]["verdict"]')" = advisory ] \
  && ok "a signer other than the AO ato-gate.json names is a finding" \
  || bad "a signer ato-gate.json does not name" "$(jq_ "$WORK/w.json" 'd["checks"]["ao-signature-sa510"]')"
rm "$P/ato-gate.json"
sed -i 's/"tier": "core"/"tier": "operational"/' "$P/system.json"

# ── secrets-scan ────────────────────────────────────────────────────────────
wv 2026-11-17
[ "$(jq_ "$WORK/w.json" 'd["checks"]["secrets-scan"]["verdict"]')" = pass ] \
  && ok "secrets-scan passes a tree with no credentials" \
  || bad "a clean tree" "$(jq_ "$WORK/w.json" 'd["checks"]["secrets-scan"]')"
# Built at runtime so this file is not itself a finding (rules/secrets.md).
python3 -c 'print("aws_access_key_id = " + "AKIA" + "IOSFODNN7" + "EXAMPLE")' > "$P/settings.ini"
wv 2026-11-17
python3 - "$WORK/w.json" <<'PY' && ok "a committed key blocks, by rule and fingerprint, never by its text" || bad "a committed key" "$(jq_ "$WORK/w.json" 'd["checks"]["secrets-scan"]')"
import json, sys
d = json.load(open(sys.argv[1])); c = d["checks"]["secrets-scan"]
assert c["verdict"] == "fail" and c["evidence"]["rule_ids"] == ["aws-access-key-id"], c
assert "EXAMPLE" not in json.dumps(c), c
assert d["exit_code"] == 4 or d["exit_code"] == 1, d["exit_code"]
PY
FP="$(python3 -c 'import hashlib; print(hashlib.sha256(("AKIA" + "IOSFODNN7" + "EXAMPLE").encode()).hexdigest())')"
mkdir -p "$P/tools"
cat > "$P/tools/secret-scan-allow.json" <<JSON
{ "suppressions": [ { "rule": "aws-access-key-id", "path": "settings.ini", "fingerprint": "$FP",
    "reason": "AWS's documented example key", "accepted_by": "Dana Reyes" } ] }
JSON
wv 2026-11-17
[ "$(jq_ "$WORK/w.json" 'd["checks"]["secrets-scan"]["verdict"]')" = pass ] \
  && [ "$(jq_ "$WORK/w.json" 'd["checks"]["secrets-scan"]["evidence"]["suppressed"]')" = 1 ] \
  && ok "a suppression by exact rule, path and fingerprint clears it" \
  || bad "a suppressed finding" "$(jq_ "$WORK/w.json" 'd["checks"]["secrets-scan"]')"
rm -r "$P/tools" "$P/settings.ini"

rm "$P/system.json"
"${EVAL[@]}" "$P" --date 2026-11-17 >/dev/null 2>&1 && rc=0 || rc=$?
[ "$rc" = 4 ] && ok "no system.json is a configuration error, exit 4" \
  || bad "no system.json is a configuration error, exit 4" "exit $rc"

echo ""
echo "$PASS passed, $FAIL failed"
[ "$FAIL" -eq 0 ]
