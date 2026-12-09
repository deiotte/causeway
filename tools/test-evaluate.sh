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
# CI on a pull request sets GITHUB_BASE_REF; every case here states its own base.
unset GITHUB_BASE_REF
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

bad_v="$(jq_ "$WORK/r.json" '[k for k, v in d["checks"].items() if k not in ("standard-currency","named-approvers","dependency-provenance","composition-state","install-scripts","shortform-closure","oneway-closure","class-scoped-closure","secrets-scan","waiver-expiry","waiver-horizon-60d","as-built-notification","adoption-horizon-60d","dr-plan-of-record","ao-signature-sa510","model-change-record","baseline-signed","trace-closure") and v["verdict"] not in ("unsupported","not_run")]')"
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

# ── Group B: reports the project's CI produces (ADR 0072) ──────────────────
E="$P/evidence"; mkdir -p "$E"
gb() { "${EVAL[@]}" "$P" --date "${1:-2026-11-17}" --json > "$WORK/g.json" || true; }
v_() { jq_ "$WORK/g.json" "d['checks']['$1']['verdict']"; }
e_() { jq_ "$WORK/g.json" "d['checks']['$1']['evidence']$2"; }

gb
[ "$(v_ sbom-drift)" = unsupported ] && [ "$(v_ known-vulnerabilities)" = unsupported ] \
  && [ "$(v_ static-analysis)" = unsupported ] && [ "$(e_ contract-tests "['reason']" | grep -c 'no JUnit')" = 1 ] \
  && ok "no report is unsupported for every Group B check, never pass" \
  || bad "missing reports are unsupported" "$(jq_ "$WORK/g.json" '{k: d["checks"][k]["verdict"] for k in ("sbom-drift","known-vulnerabilities","static-analysis","contract-tests")}')"

# sbom-drift: CycloneDX, the build's own root component never counts.
cdx() { python3 - "$@" <<'PY'
import json, sys
out, ver = sys.argv[1], sys.argv[2]
comps = [{"type": "library", "name": "requests", "version": "2.32.3", "purl": "pkg:pypi/requests@2.32.3"},
         {"type": "library", "group": "org.acme", "name": "core", "version": ver,
          "components": [{"type": "library", "name": "idna", "version": "3.7", "purl": "pkg:pypi/idna@3.7"}]}]
if len(sys.argv) > 3:
    comps.append({"type": "library", "name": sys.argv[3], "version": "1.0.0", "purl": f"pkg:npm/{sys.argv[3]}@1.0.0"})
json.dump({"bomFormat": "CycloneDX", "specVersion": "1.6",
           "metadata": {"component": {"name": "the-app", "version": sys.argv[2] + "-build"}},
           "components": comps}, open(out, "w"))
PY
}
cdx "$E/sbom-baseline.json" 1.4.0; cdx "$E/sbom.json" 1.4.0
gb
[ "$(v_ sbom-drift)" = pass ] && [ "$(e_ sbom-drift "['component_count']")" = 3 ] \
  && ok "sbom-drift: same inventory passes; nested components count, the root does not" \
  || bad "sbom-drift baseline match" "$(e_ sbom-drift '')"
cdx "$E/sbom.json" 1.5.0 left-pad
gb
[ "$(v_ sbom-drift)" = fail ] && [ "$(e_ sbom-drift "['drift_added']")" = "['pkg:npm/left-pad@1.0.0']" ] \
  && [ "$(e_ sbom-drift "['drift_changed']")" = "['org.acme/core: 1.4.0 -> 1.5.0']" ] \
  && ok "sbom-drift: an added component and a version shift are drift, and block" \
  || bad "sbom-drift drift" "$(e_ sbom-drift '')"
python3 - "$E/sbom.json" <<'PY'
import json, sys
json.dump({"spdxVersion": "SPDX-2.3", "documentDescribes": ["SPDXRef-app"], "packages": [
  {"SPDXID": "SPDXRef-app", "name": "the-app", "versionInfo": "9.9"},
  {"SPDXID": "SPDXRef-1", "name": "requests", "versionInfo": "2.32.3",
   "externalRefs": [{"referenceType": "purl", "referenceLocator": "pkg:pypi/requests@2.32.3"}]},
  {"SPDXID": "SPDXRef-2", "name": "org.acme/core", "versionInfo": "1.4.0"},
  {"SPDXID": "SPDXRef-3", "name": "idna", "versionInfo": "3.7",
   "externalRefs": [{"referenceType": "purl", "referenceLocator": "pkg:pypi/idna@3.7"}]}]}, open(sys.argv[1], "w"))
PY
gb
[ "$(v_ sbom-drift)" = pass ] && [ "$(e_ sbom-drift "['sbom_format']")" = SPDX ] \
  && ok "sbom-drift: an SPDX build against a CycloneDX baseline compares by purl, the described root excluded" \
  || bad "sbom-drift SPDX" "$(e_ sbom-drift '')"
echo '{"not": "an sbom"}' > "$E/sbom.json"
gb
[ "$(v_ sbom-drift)" = error ] && ok "sbom-drift: a file that is neither format is an error, not a pass" || bad "sbom-drift unknown format" "$(v_ sbom-drift)"
rm "$E/sbom.json" "$E/sbom-baseline.json"

# known-vulnerabilities: age against the window, the exploited list's due date.
vr() { python3 -c 'import json,sys; json.dump({"generated": "2026-11-17", "sources": ["osv"], "matches": json.loads(sys.argv[2])}, open(sys.argv[1], "w"))' "$E/vulnerabilities.json" "$1"; }
vr '[{"component": "a", "version": "1", "advisory": "GHSA-1", "severity": "high", "first_seen": "2026-10-18"}]'
gb
[ "$(v_ known-vulnerabilities)" = pass ] && [ "$(e_ known-vulnerabilities "['oldest_open_days']")" = 30 ] \
  && ok "known-vulnerabilities: a high open exactly 30 days is inside its window" \
  || bad "high at 30 days" "$(e_ known-vulnerabilities '')"
vr '[{"component": "a", "version": "1", "advisory": "GHSA-1", "severity": "HIGH", "first_seen": "2026-10-17"}]'
gb
[ "$(v_ known-vulnerabilities)" = advisory ] && [ "$(e_ known-vulnerabilities "['past_window']" | grep -c 'open 31d')" = 1 ] \
  && ok "known-vulnerabilities: 31 days is past it (a finding while the cell is warn)" \
  || bad "high at 31 days" "$(e_ known-vulnerabilities '')"
vr '[{"component": "b", "version": "2", "advisory": "CVE-2", "severity": "moderate", "first_seen": "2026-11-10", "known_exploited": {"list": "CISA KEV", "due": "2026-11-16"}}, {"component": "c", "version": "3", "advisory": "CVE-3", "severity": "weird", "first_seen": "2026-11-01"}]'
gb
python3 - "$WORK/g.json" <<'PY' && ok "known-vulnerabilities: a known-exploited match takes the list's earlier due date; an unrated one gets the critical window" || bad "kev and unrated" "$(e_ known-vulnerabilities '')"
import json, sys
ev = json.load(open(sys.argv[1]))["checks"]["known-vulnerabilities"]["evidence"]
assert any("CVE-2" in p and "due 2026-11-16" in p for p in ev["past_window"]), ev
assert any("CVE-3" in p for p in ev["past_window"]) and ev["unrated_as_critical"] == ["c@3 CVE-3"], ev
assert ev["known_exploited"] == ["b@2 CVE-2"] and ev["findings_by_severity"]["critical"] == 1, ev
PY
echo '{ "vulnerability_windows": { "high": 20, "low": 400 } }' > "$P/ato-gate.json"
vr '[{"component": "a", "version": "1", "advisory": "GHSA-1", "severity": "high", "first_seen": "2026-10-25"}]'
gb
python3 - "$WORK/g.json" <<'PY' && ok "ato-gate.json shortens a window and cannot lengthen one" || bad "window overrides" "$(e_ known-vulnerabilities '')"
import json, sys
ev = json.load(open(sys.argv[1]))["checks"]["known-vulnerabilities"]["evidence"]
assert ev["windows_applied"]["high"] == 20 and ev["windows_applied"]["low"] == 180, ev
assert len(ev["past_window"]) == 1 and "windows_not_lengthened" in ev, ev
PY
rm "$P/ato-gate.json"

# First-seen comes from an earlier receipt when the scanner does not supply it.
vr '[{"component": "a", "version": "1", "advisory": "GHSA-1", "severity": "high"}]'
"${EVAL[@]}" "$P" --date 2026-09-01 --receipt --advisory > /dev/null 2>&1
ls "$E"/sbom-runs/2026-09-01T*.json >/dev/null 2>&1 && ok "--receipt writes evidence/sbom-runs/<date>T<time>Z.json" || bad "--receipt writes a receipt"
gb 2026-11-17
[ "$(e_ known-vulnerabilities "['matches_seen'][0]['first_seen']")" = 2026-09-01 ] \
  && [ "$(v_ known-vulnerabilities)" = advisory ] \
  && ok "a match with no first_seen keeps the date its first receipt recorded, so regenerating the report does not reset the clock" \
  || bad "first-seen from receipts" "$(e_ known-vulnerabilities '')"
python3 - "$E"/sbom-runs/2026-09-01T*.json <<'PY' && ok "the receipt carries the §7 causeway block and the §11 replay fields" || bad "receipt contents"
import json, sys
r = json.load(open(sys.argv[1]))
c = r["causeway"]
for k in ("tier", "criticality_class", "gate_profile", "release_state", "release_proof", "spine_version",
          "spine_closed_against", "rows_in_scope", "rows_closed", "rows_in_adoption", "named_approvers_present",
          "standard_age_days", "tests_with_source"):
    assert k in c, k
assert c["gate_profile"] == "G0" and c["release_state"] == "pre_release", c
assert r["bundle_digest"].startswith("sha256:") and r["engine"]["name"] == "causeway-reference-evaluator", r
assert r["engine_contract"]["sbom-drift"] == 1 and "ci-results" in r["input_classes"], r
assert r["partial"] is True and "known-vulnerabilities" in r["checks"], r
PY
rm -r "$E/sbom-runs" "$E/vulnerabilities.json"

# static-analysis: SARIF 2.1.0, justified or unresolved.
sarif() { python3 - "$E/static-analysis.sarif" "$1" <<'PY'
import json, sys
json.dump({"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "semgrep",
  "rules": [{"id": "sql-injection", "defaultConfiguration": {"level": "error"}}, {"id": "style"}]}},
  "results": json.loads(sys.argv[2])}]}, open(sys.argv[1], "w"))
PY
}
loc='"locations": [{"physicalLocation": {"artifactLocation": {"uri": "app/db.py"}, "region": {"startLine": 12}}}]'
sarif "[{\"ruleId\": \"style\", \"level\": \"warning\"}, {\"ruleId\": \"x\", \"kind\": \"pass\", \"level\": \"error\"}]"
gb
[ "$(v_ static-analysis)" = pass ] && [ "$(e_ static-analysis "['results_by_level']['warning']")" = 1 ] \
  && ok "static-analysis: a warning never fails, and a result whose kind is pass has no level" \
  || bad "warnings pass" "$(e_ static-analysis '')"
sarif "[{\"ruleId\": \"sql-injection\", \"ruleIndex\": 0, $loc}]"
gb
[ "$(v_ static-analysis)" = advisory ] && [ "$(e_ static-analysis "['errors_unresolved']")" = "['sql-injection app/db.py:12']" ] \
  && ok "static-analysis: an error-level result (level from the rule's default) with no suppression is unresolved" \
  || bad "unresolved error" "$(e_ static-analysis '')"
sarif "[{\"ruleId\": \"sql-injection\", \"level\": \"error\", $loc, \"suppressions\": [{\"kind\": \"inSource\", \"justification\": \"\"}]}]"
gb
[ "$(v_ static-analysis)" = advisory ] && [ "$(e_ static-analysis "['suppressions_without_justification']")" = 1 ] \
  && ok "static-analysis: a suppression with no justification is still unresolved, and is counted" \
  || bad "unjustified suppression" "$(e_ static-analysis '')"
sarif "[{\"ruleId\": \"sql-injection\", \"level\": \"error\", $loc, \"suppressions\": [{\"kind\": \"inSource\", \"justification\": \"parameterized two lines up\"}]}]"
gb
[ "$(v_ static-analysis)" = pass ] && ok "static-analysis: a justified suppression resolves it" || bad "justified suppression" "$(e_ static-analysis '')"
echo '{"version": "2.0.0", "runs": []}' > "$E/static-analysis.sarif"
gb
[ "$(v_ static-analysis)" = error ] && ok "static-analysis: anything but SARIF 2.1.0 is an error" || bad "sarif version" "$(v_ static-analysis)"
rm "$E/static-analysis.sarif"

# contract-tests: JUnit XML, read at G2 where the cell blocks.
sed -i 's/"tier": "operational"/"tier": "core"/' "$P/system.json"
mkdir -p "$E/contract-tests"
cat > "$E/contract-tests/pact.xml" <<'XML'
<testsuites><testsuite name="billing-consumer" tests="4" failures="0" errors="0" skipped="1"/>
<testsuite name="portal-consumer" tests="3" failures="1" errors="0"/></testsuites>
XML
gb
[ "$(v_ contract-tests)" = fail ] && [ "$(e_ contract-tests "['red_suites']")" = "['portal-consumer']" ] \
  && [ "$(e_ contract-tests "['passed']")" = 5 ] \
  && ok "contract-tests: a red suite blocks at G2 and is named" \
  || bad "red contract suite" "$(e_ contract-tests '')"
echo '{ "exclusions": [ { "check": "contract-tests", "reason": "portal retiring", "expires": "2026-12-31" } ] }' > "$P/ato-gate.json"
gb
[ "$(v_ contract-tests)" = waived ] && ok "contract-tests: a live gate exclusion waives it, dated" || bad "contract-tests exclusion" "$(v_ contract-tests)"
rm "$P/ato-gate.json"
sed -i 's/failures="1"/failures="0"/' "$E/contract-tests/pact.xml"
gb
[ "$(v_ contract-tests)" = pass ] && ok "contract-tests: every suite green passes" || bad "green contracts" "$(e_ contract-tests '')"
rm -r "$E"
sed -i 's/"tier": "core"/"tier": "operational"/' "$P/system.json"

# tests-with-source: the changed-file set against a base, in a real git history.
G="$WORK/gitproj"; mkdir -p "$G"; cp -r "$P/." "$G/"
gq() { git -C "$G" -c user.name=t -c user.email=t@example.com "$@" >/dev/null; }
printf 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa  tools/vendored.py\n' >> "$G/.causeway-lock"
mkdir -p "$G/src" "$G/tests" "$G/tools"; echo 'x = 1' > "$G/src/app.py"; echo 'y = 1' > "$G/src/old.py"
echo 'z = 1' > "$G/tools/vendored.py"; echo 'def test(): pass' > "$G/tests/test_app.py"
gq init -q -b main; gq add -A; gq commit -q -m base
tw() { "${EVAL[@]}" "$G" --date 2026-11-17 --base main --json > "$WORK/t.json" || true; jq_ "$WORK/t.json" "d['checks']['tests-with-source']$1"; }
gq checkout -q -b change
echo 'x = 2' > "$G/src/app.py"; gq commit -qam "source only"
[ "$(tw "['verdict']")" = advisory ] && [ "$(tw "['evidence']['reason']")" = source-without-tests ] \
  && ok "tests-with-source: source changed and no test touched is a finding (warn at G0)" \
  || bad "source without tests" "$(tw "")"
echo 'def test(): assert True' > "$G/tests/test_app.py"; gq commit -qam "and a test"
[ "$(tw "['verdict']")" = pass ] && ok "tests-with-source: the whole change is judged, so a test in a later commit counts" || bad "source with tests" "$(tw "")"
gq checkout -q main; gq checkout -q -b cleanup
gq rm -q src/old.py; gq mv src/app.py src/application.py; echo 'z = 2' > "$G/tools/vendored.py"
printf '# notes\n' > "$G/NOTES.md"; gq add -A; gq commit -qm "delete, rename, vendored, docs"
[ "$(tw "['verdict']")" = not_applicable ] && [ "$(tw "['evidence']['reason']")" = all-excluded ] \
  && [ "$(tw "['evidence']['excluded']")" = "{'deletions': 1, 'renames_100': 1}" ] \
  && ok "tests-with-source: a pure deletion, a 100% rename, a vendored file and docs leave nothing to test" \
  || bad "the two subtractions" "$(tw "")"
"${EVAL[@]}" "$G" --date 2026-11-17 --json > "$WORK/t.json" || true
[ "$(jq_ "$WORK/t.json" "d['checks']['tests-with-source']['verdict']")" = unsupported ] \
  && ok "tests-with-source: with no base to compare against it is unsupported" || bad "no base" "$(jq_ "$WORK/t.json" "d['checks']['tests-with-source']")"
GITHUB_BASE_REF=no-such-branch "${EVAL[@]}" "$G" --date 2026-11-17 --json > "$WORK/t.json" || true
[ "$(jq_ "$WORK/t.json" "d['checks']['tests-with-source']['verdict']")" = unsupported ] \
  && ok "tests-with-source: a GITHUB_BASE_REF this checkout lacks is unsupported, not an error" || bad "missing implicit base" "$(jq_ "$WORK/t.json" "d['checks']['tests-with-source']")"
"${EVAL[@]}" "$G" --date 2026-11-17 --base no-such-branch --json > "$WORK/t.json" || true
[ "$(jq_ "$WORK/t.json" "d['checks']['tests-with-source']['verdict']")" = error ] \
  && ok "tests-with-source: an explicit --base that does not resolve is an error" || bad "missing explicit base" "$(jq_ "$WORK/t.json" "d['checks']['tests-with-source']")"
gq tag v1.0.0
[ "$(tw "['evidence']['release_proof']")" = lightweight-tag ] && [ "$(tw "['evidence']['release_state']")" = released ] \
  && ok "release_state: a lightweight tag (what the GitHub web page makes) is a release" || bad "lightweight tag" "$(tw "['evidence']")"
gq tag -a v1.0.1 -m "annotated"
[ "$(tw "['evidence']['release_proof']")" = annotated-tag ] \
  && ok "release_state: an annotated tag outranks it" || bad "annotated tag" "$(tw "['evidence']")"

# model-change-record and baseline-signed: the version of record (ADRs 0073, 0074).
mc() { "${EVAL[@]}" "$G" --date 2026-11-17 --base main --json > "$WORK/m.json" || true; jq_ "$WORK/m.json" "d['checks']['$1']$2"; }
[ "$(mc model-change-record "['verdict']")" = not_applicable ] && [ "$(mc baseline-signed "['verdict']")" = not_applicable ] \
  && ok "model-change-record and baseline-signed: not applicable where no governed artifact is declared" \
  || bad "not applicable without governed.json" "$(mc model-change-record "") $(mc baseline-signed "")"
gq checkout -q main
mkdir -p "$G/baselines" "$G/models" "$G/changes"
cp "$STANDARD_DIR/templates/baselines-governed.json" "$G/baselines/governed.json"
printf 'part def Tank;\n' > "$G/models/tank.sysml"; printf 'part def Pump;\n' > "$G/models/pump.sysml"
gq add -A; gq commit -qm "governed models"
gq checkout -q -b model-edit
printf 'part def Tank { attribute capacity; }\n' > "$G/models/tank.sysml"; gq commit -qam "edit without a record"
[ "$(mc model-change-record "['verdict']")" = advisory ] && [ "$(mc model-change-record "['evidence']['uncovered']")" = "['models/tank.sysml']" ] \
  && ok "model-change-record: a governed model changed with no change record is a finding" \
  || bad "model change without record" "$(mc model-change-record "")"
printf -- '---\nmcr: "0001"\napprover:\n  name:\n  role: CCB chair\nartifacts: [models/tank.sysml]\n---\n' > "$G/changes/MCR-0001-capacity.md"
gq add -A; gq commit -qm "record, no approver"
[ "$(mc model-change-record "['evidence']['records_without_approver']")" = "['changes/MCR-0001-capacity.md']" ] \
  && ok "model-change-record: a change record with no approver's name does not cover the change" \
  || bad "record without approver" "$(mc model-change-record "")"
printf -- '---\nmcr: "0001"\napprover:\n  name: Pat Doe\n  role: CCB chair\nartifacts:\n  - models/tank.sysml\n---\n' > "$G/changes/MCR-0001-capacity.md"
gq commit -qam "approver named"
grep -q "made_by.kind" <<<"$(mc model-change-record "['evidence']['records_without_provenance']")" \
  && ok "model-change-record: a record that does not say what made the edit is a finding (contract 2)" \
  || bad "record without made_by" "$(mc model-change-record "")"
printf -- '---\nmcr: "0001"\napprover:\n  name: Pat Doe\n  role: CCB chair\nmade_by:\n  kind: person\nartifacts:\n  - models/tank.sysml\n---\n' > "$G/changes/MCR-0001-capacity.md"
gq commit -qam "made by a person"
[ "$(mc model-change-record "['verdict']")" = pass ] \
  && ok "model-change-record: a named approver and every changed file listed passes (block-list form too)" \
  || bad "covered change" "$(mc model-change-record "")"
gq rm -q models/pump.sysml; gq commit -qm "delete pump"
[ "$(mc model-change-record "['evidence']['uncovered']")" = "['models/pump.sysml']" ] \
  && ok "model-change-record: deleting a governed model is a change that needs its record" \
  || bad "deletion uncovered" "$(mc model-change-record "")"
"${EVAL[@]}" "$G" --date 2026-11-17 --json > "$WORK/m.json" || true
[ "$(jq_ "$WORK/m.json" "d['checks']['model-change-record']['verdict']")" = unsupported ] \
  && ok "model-change-record: with no base it is unsupported" || bad "model-change-record no base" "$(jq_ "$WORK/m.json" "d['checks']['model-change-record']")"
# baseline-signed reads what tools/baseline.py writes.
ssh-keygen -q -t ed25519 -N '' -C t -f "$WORK/bkey" >/dev/null
printf 'pat@example.invalid namespaces="causeway-baseline" %s\n' "$(cut -d' ' -f1-2 "$WORK/bkey.pub")" > "$G/baselines/allowed-signers"
BLT=(python3 -I "$STANDARD_DIR/tools/baseline.py")
(cd "$G" && "${BLT[@]}" cut B1 --date 2026-11-10 --approver-name "Pat Doe" --approver-role "CCB chair" \
   --principal pat@example.invalid --change-record changes/MCR-0001-capacity.md >/dev/null)
[ "$(mc baseline-signed "['verdict']")" = advisory ] && grep -q "no signature" <<<"$(mc baseline-signed "['evidence']['failures']")" \
  && ok "baseline-signed: a published baseline with no signature is a finding" || bad "unsigned baseline" "$(mc baseline-signed "")"
(cd "$G" && "${BLT[@]}" sign B1 --key "$WORK/bkey" >/dev/null)
[ "$(mc baseline-signed "['verdict']")" = pass ] && [ "$(mc baseline-signed "['evidence']['latest']")" = B1 ] \
  && ok "baseline-signed: a signed baseline that ties passes" || bad "signed baseline" "$(mc baseline-signed "")"
gq add -A; gq commit -qm "publish B1"
sed -i 's/ 2026-11-10 / 2026-11-11 /' "$G/baselines/PUBLISHED"; gq commit -qam "edit a published line"
grep -q "edited, not appended\|differs from the register" <<<"$(mc baseline-signed "['evidence']['failures']")" \
  && ok "baseline-signed: a published line edited after the fact is a finding" || bad "edited register" "$(mc baseline-signed "")"
gq checkout -q HEAD~1 -- baselines/PUBLISHED
mv "$G/baselines/allowed-signers" "$WORK/as"
[ "$(mc baseline-signed "['verdict']")" = advisory ] \
  && ok "baseline-signed: no allowed-signers file is the project's finding, not a pass" || bad "no allowed-signers" "$(mc baseline-signed "")"
mv "$WORK/as" "$G/baselines/allowed-signers"

# made_by for an AI edit: agent, model, task, and the latest published baseline (ADR 0077).
rec() { printf -- '---\nmcr: "0001"\napprover:\n  name: Pat Doe\n  role: CCB chair\nmade_by:\n%bartifacts: [models/tank.sysml, models/pump.sysml]\n---\n' "$1" > "$G/changes/MCR-0001-capacity.md"; }
prov() { mc model-change-record "['evidence']['records_without_provenance']"; }
rec '  kind: ai\n  agent: Claude Code 2.1\n'
grep -q "made_by.model is empty" <<<"$(prov)" && grep -q "made_by.started_from is empty" <<<"$(prov)" \
  && ok "made_by: an AI edit that names no model version or starting baseline is a finding" || bad "ai provenance incomplete" "$(prov)"
rec '  kind: ai\n  agent: Claude Code 2.1\n  model: example-model-1\n  task: raise tank capacity to 60 L\n  started_from: B9\n'
grep -q "B9 is not a published baseline" <<<"$(prov)" \
  && ok "made_by: started_from must be a published baseline" || bad "unknown started_from" "$(prov)"
rec '  kind: ai\n  agent: Claude Code 2.1\n  model: example-model-1\n  task: raise tank capacity to 60 L\n  started_from: B1\n'
[ "$(prov)" = "{}" ] && [ "$(mc model-change-record "['verdict']")" = pass ] \
  && ok "made_by: an AI edit from the latest baseline, with its model and task, passes" || bad "ai provenance complete" "$(mc model-change-record "")"
gq add -A; gq commit -qm "ai record"
(cd "$G" && "${BLT[@]}" cut B2 --date 2026-11-12 --approver-name "Pat Doe" --approver-role "CCB chair" \
   --principal pat@example.invalid --change-record changes/MCR-0001-capacity.md >/dev/null)
grep -q "B1 is superseded by B2" <<<"$(prov)" \
  && ok "made_by: an edit that started from a superseded baseline is a finding" || bad "superseded started_from" "$(prov)"
gq checkout -q -- baselines; gq clean -qfd baselines
rec '  kind: tool\n'
grep -q "made_by.agent is empty for a tool edit" <<<"$(prov)" \
  && ok "made_by: a tool edit names the tool" || bad "tool provenance" "$(prov)"
gq checkout -q -- changes

# trace-closure: every requirement satisfied and verified (ADR 0075).
T="$WORK/traced"; mkdir -p "$T"; cp -r "$P/." "$T/"; rm -rf "${T:?}/baselines"
tc() { "${EVAL[@]}" "$T" --date 2026-11-17 --json > "$WORK/tc.json" || true; jq_ "$WORK/tc.json" "d['checks']['trace-closure']$1"; }
[ "$(tc "['verdict']")" = not_applicable ] \
  && ok "trace-closure: not applicable where no requirement has a short name" || bad "trace not applicable" "$(tc "")"
mkdir -p "$T/models"
cat > "$T/models/v.sysml" <<'SYSML'
package V {
    requirement def <'VR-1'> MaxMass;
    requirement def <'VR-2'> MinRange;
    part car;
    satisfy MaxMass by car;
    satisfy MinRange by car;
    verification def MassTest { objective { verify MaxMass; } }
}
SYSML
echo '{}' > "$T/ato-gate.json"
[ "$(tc "['verdict']")" = advisory ] && [ "$(tc "['evidence']['unverified']")" = "['VR-2']" ] \
  && ok "trace-closure: an unverified requirement is a finding while the check warns" || bad "trace unverified" "$(tc "")"
echo '{ "exclusions": [ { "check": "trace-closure", "reason": "range test booked", "expires": "2027-01-31" } ] }' > "$T/ato-gate.json"
[ "$(tc "['verdict']")" = advisory ] \
  && ok "trace-closure: an exclusion that lists no requirement covers nothing" || bad "blanket exclusion" "$(tc "")"
echo '{ "exclusions": [ { "check": "trace-closure", "requirements": ["VR-2"], "reason": "range test booked", "expires": "2027-01-31" } ] }' > "$T/ato-gate.json"
[ "$(tc "['verdict']")" = waived ] && [ "$(tc "['evidence']['waived']")" = "['VR-2']" ] \
  && ok "trace-closure: an exclusion naming the open requirement waives it, dated" || bad "trace waived" "$(tc "")"
echo '{ "exclusions": [ { "check": "trace-closure", "requirements": ["VR-2"], "reason": "range test booked", "expires": "2026-10-31" } ] }' > "$T/ato-gate.json"
[ "$(tc "['verdict']")" = advisory ] \
  && ok "trace-closure: an expired exclusion waives nothing" || bad "expired trace exclusion" "$(tc "")"
printf '    verification def RangeDrive { objective { verify MinRange; } }\n' > "$T/models/w.sysml"
[ "$(tc "['verdict']")" = pass ] && [ "$(tc "['evidence']['requirements']")" = 2 ] \
  && ok "trace-closure: every requirement satisfied and verified passes" || bad "trace closed" "$(tc "")"
printf 'verification def Ghost { objective { verify NoSuch; } }\n' >> "$T/models/w.sysml"
echo '{ "exclusions": [ { "check": "trace-closure", "requirements": ["NoSuch"], "reason": "x", "expires": "2027-01-31" } ] }' > "$T/ato-gate.json"
[ "$(tc "['verdict']")" = advisory ] && grep -q NoSuch <<<"$(tc "['evidence']['dangling']")" \
  && ok "trace-closure: a verify naming no requirement is a finding no exclusion covers" || bad "trace dangling" "$(tc "")"

# Conditional spine rows (◇): SA-10 is owed only when the repository declares an
# engineering model in baselines/governed.json (spine v0.9, ADR 0076).
ow() { "${EVAL[@]}" "$T" --date 2026-11-17 --json > "$WORK/ow.json" || true; jq_ "$WORK/ow.json" "d['checks']['oneway-closure']['evidence']$1"; }
n_without="$(ow "['rows_in_scope']")"
grep -q "SA-10" <<<"$(ow "['open_rows']")" && sa10_without=yes || sa10_without=no
mkdir -p "$T/baselines"; cp "$STANDARD_DIR/templates/baselines-governed.json" "$T/baselines/governed.json"
n_with="$(ow "['rows_in_scope']")"
[ "$sa10_without" = no ] && [ "$n_with" = "$((n_without + 1))" ] \
  && grep -q "SA-10.2" <<<"$(ow "['open_rows'] + d['checks']['oneway-closure']['evidence'].get('rows_in_adoption', [])")" \
  && ok "conditional rows: SA-10.2 is owed only once the repository declares an engineering model" \
  || bad "conditional rows" "without: $n_without, with: $n_with"
grep -q "SA-11" <<<"$(ow "['open_rows'] + d['checks']['oneway-closure']['evidence'].get('rows_in_adoption', [])")" \
  && bad "conditional rows" "a governed.json with no governs list owes SA-11" \
  || ok "conditional rows: a governed.json with no governs list owes SA-10 and not SA-11"

# SA-11 (spine v0.10, ADR 0079): owed when governed.json governs hardware design
# files. A design-only project owes SA-11 and not SA-10; one that governs both
# owes both; a malformed governs list owes both, so it never narrows scope.
gov() { python3 - "$T/baselines/governed.json" "$1" <<'PY'
import json, sys
p, kinds = sys.argv[1], sys.argv[2]
g = json.load(open(p))
g["governs"] = json.loads(kinds)
json.dump(g, open(p, "w"))
PY
}
owed() { ow "['open_rows'] + d['checks']['oneway-closure']['evidence'].get('rows_in_adoption', [])"; }
gov '["hardware-design"]'; o="$(owed)"; n_hw="$(ow "['rows_in_scope']")"
grep -q "SA-11.2" <<<"$o" && grep -q "SA-11.3" <<<"$o" && ! grep -q "SA-10.2" <<<"$o" \
  && [ "$n_hw" = "$((n_without + 2))" ] \
  && ok "conditional rows: a design-only project owes SA-11.2 and SA-11.3 and not SA-10.2" \
  || bad "hardware-design" "in scope: $n_hw; owed: $o"
gov '["system-model", "hardware-design"]'; o="$(owed)"
grep -q "SA-10.2" <<<"$o" && grep -q "SA-11.3" <<<"$o" && [ "$(ow "['rows_in_scope']")" = "$((n_without + 3))" ] \
  && ok "conditional rows: a project that governs both owes both sections" || bad "both kinds" "$o"
gov '["cad"]'; o="$(owed)"
grep -q "SA-10.2" <<<"$o" && grep -q "SA-11.2" <<<"$o" \
  && ok "conditional rows: an unknown governs kind owes both sections, the strict default" || bad "unknown kind" "$o"
gov '[]'; o="$(owed)"
grep -q "SA-10.2" <<<"$o" && grep -q "SA-11.2" <<<"$o" \
  && ok "conditional rows: an empty governs list owes both sections" || bad "empty governs" "$o"
rm -rf "${T:?}/baselines"

rm "$P/system.json"
"${EVAL[@]}" "$P" --date 2026-11-17 >/dev/null 2>&1 && rc=0 || rc=$?
[ "$rc" = 4 ] && ok "no system.json is a configuration error, exit 4" \
  || bad "no system.json is a configuration error, exit 4" "exit $rc"

echo ""
echo "$PASS passed, $FAIL failed"
[ "$FAIL" -eq 0 ]
