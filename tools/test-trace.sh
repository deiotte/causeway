#!/usr/bin/env bash
# test-trace.sh — the digital thread is read from SysML v2 text: requirement
# short names, satisfy and verify, and nothing inside a comment. ADR 0075.
#
#   ./tools/test-trace.sh
#
# Offline. Every model here is written at runtime.
set -euo pipefail

STANDARD_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TR=(python3 -I "$STANDARD_DIR/tools/trace.py")
IMPACT="$STANDARD_DIR/tools/impact.sh"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

PASS=0
FAIL=0
ok()  { PASS=$((PASS + 1)); echo "  ok    $1"; }
bad() { FAIL=$((FAIL + 1)); echo "  FAIL  $1"; [ -z "${2:-}" ] || echo "        $2"; }
q() { # <json file> <python expression over d>
  python3 -c "import json,sys; d=json.load(open(sys.argv[1])); print($2)" "$1"
}
run() { # <dir> [args] → $WORK/t.json, RC
  set +e; "${TR[@]}" "$1" --json "${@:2}" > "$WORK/t.json"; RC=$?; set -e
}

echo "trace.py — requirements, satisfy and verify in SysML v2 text"

P="$WORK/p"; mkdir -p "$P/models/sub" "$P/node_modules/x"
cat > "$P/models/vehicle.sysml" <<'EOF'
package Demo {
    requirement def <'VR-1'> MaxMass {
        doc /* Mass at most 1800 kg. An example: satisfy MaxMass by nothing; */
        attribute limit : MassValue = 1800 [kg];
    }
    requirement def <'VR-2'> 'Minimum Range' { }
    requirement <'VR-3'> braking : BrakingReq;
    part def Vehicle;
    part car : Vehicle;
    satisfy MaxMass by car;
    satisfy 'VR-2' by Demo::car;
    // satisfy braking by car;   a commented-out relationship is not one
    /* verify requirement braking; */
    verification def MassTest {
        objective { verify MaxMass; }
    }
}
EOF
cat > "$P/models/sub/tests.sysml" <<'EOF'
package Tests {
    verification def RangeDrive {
        subject car;
        objective {
            verify requirement Demo::'Minimum Range';
        }
    }
    verification def Ghost { objective { verify NoSuchRequirement; } }
    satisfy Missing by car;
}
EOF
printf "requirement def <'NM-1'> Ignored;\n" > "$P/node_modules/x/lib.sysml"

run "$P"
[ "$(q "$WORK/t.json" "sorted(d['requirements'])")" = "['VR-1', 'VR-2', 'VR-3']" ] \
  && ok "requirements are found by short name, in defs and usages, quoted names too" \
  || bad "requirements found" "$(cat "$WORK/t.json")"
[ "$(q "$WORK/t.json" "len(d['files'])")" = 2 ] && ok "node_modules is not read for models" || bad "skip dirs" "$(q "$WORK/t.json" "d['files']")"
[ "$(q "$WORK/t.json" "[s['element'] for s in d['requirements']['VR-1']['satisfied_by']]")" = "['car']" ] \
  && ok "satisfy by name resolves to the requirement's ID" || bad "satisfy by name" "$(q "$WORK/t.json" "d['requirements']['VR-1']")"
[ "$(q "$WORK/t.json" "[s['element'] for s in d['requirements']['VR-2']['satisfied_by']]")" = "['car']" ] \
  && ok "satisfy by quoted short name and a qualified element resolves" || bad "satisfy by id" "$(q "$WORK/t.json" "d['requirements']['VR-2']")"
[ "$(q "$WORK/t.json" "[v['verification'] for v in d['requirements']['VR-2']['verified_by']]")" = "['RangeDrive']" ] \
  && ok "verify across files, qualified and quoted, belongs to its enclosing verification" \
  || bad "verify across files" "$(q "$WORK/t.json" "d['requirements']['VR-2']")"
[ "$(q "$WORK/t.json" "d['requirements']['VR-3']['satisfied_by'] + d['requirements']['VR-3']['verified_by']")" = "[]" ] \
  && ok "relationships inside // and /* */ comments are not relationships" \
  || bad "comments ignored" "$(q "$WORK/t.json" "d['requirements']['VR-3']")"
[ "$(q "$WORK/t.json" "d['requirements']['VR-1']['satisfied_by'].__len__()")" = 1 ] \
  && ok "an example inside a doc comment is not read" || bad "doc comment" "$(q "$WORK/t.json" "d['requirements']['VR-1']")"
[ "$(q "$WORK/t.json" "d['requirements']['VR-1']['text']")" = "Mass at most 1800 kg. An example: satisfy MaxMass by nothing;" ] \
  && ok "the requirement's doc text is kept for the report" || bad "doc text" "$(q "$WORK/t.json" "d['requirements']['VR-1']['text']")"
[ "$(q "$WORK/t.json" "sorted(x['ref'] for x in d['open']['dangling'])")" = "['Missing', 'NoSuchRequirement']" ] \
  && ok "a satisfy or verify naming no requirement is dangling" || bad "dangling" "$(q "$WORK/t.json" "d['open']")"
[ "$RC" = 3 ] && [ "$(q "$WORK/t.json" "d['open']['unverified']")" = "['VR-3']" ] \
  && [ "$(q "$WORK/t.json" "d['open']['unsatisfied']")" = "['VR-3']" ] \
  && ok "an open requirement exits 3 and is listed unsatisfied and unverified" || bad "open ends" "exit $RC $(q "$WORK/t.json" "d['open']")"

run "$P" --id VR-2
[ "$RC" = 0 ] && [ "$(q "$WORK/t.json" "d['name']")" = "Minimum Range" ] && ok "--id reports one requirement" || bad "--id" "exit $RC"
run "$P" --id VR-9
[ "$RC" = 3 ] && ok "--id for an ID the model lacks exits 3" || bad "--id missing" "exit $RC"

# A project with baselines/governed.json: only governed .sysml files are the model.
mkdir -p "$P/baselines" "$P/scratch"
printf '{"schema":"causeway-governed/1","artifacts":["models/**/*.sysml"]}\n' > "$P/baselines/governed.json"
printf "requirement def <'SC-1'> Draft;\n" > "$P/scratch/draft.sysml"
run "$P"
[ "$(q "$WORK/t.json" "'SC-1' in d['requirements']")" = False ] \
  && ok "with governed.json, only governed .sysml files are read" || bad "governed scope" "$(q "$WORK/t.json" "d['files']")"

# A fully closed model exits 0.
C="$WORK/closed"; mkdir -p "$C"
cat > "$C/m.sysml" <<'EOF'
package C {
    requirement def <'R-1'> One;
    part p;
    satisfy One by p;
    verification def T { objective { verify One; } }
}
EOF
run "$C"
[ "$RC" = 0 ] && ok "every requirement satisfied and verified exits 0" || bad "closed model" "exit $RC $(cat "$WORK/t.json")"
E="$WORK/empty"; mkdir -p "$E"
run "$E"
[ "$RC" = 0 ] && [ "$(q "$WORK/t.json" "d['requirements']")" = "{}" ] && ok "no model is no requirement, not an error" || bad "empty" "exit $RC"

# impact.sh follows a requirement ID into the model and the change records.
mkdir -p "$P/changes" "$P/decisions"
printf -- '---\nmcr: "0001"\n---\nRaises VR-2 margin.\n' > "$P/changes/MCR-0001-range.md"
OUT="$(bash "$IMPACT" VR-2 "$P")"
grep -q "In the model: Minimum Range at models/vehicle.sysml:6" <<<"$OUT" \
  && grep -q "verified by:  RangeDrive" <<<"$OUT" && grep -q "Model changes that name it: changes/MCR-0001-range.md" <<<"$OUT" \
  && ok "impact.sh shows where a requirement lives, what satisfies and verifies it, and the changes naming it" \
  || bad "impact.sh model section" "$OUT"
OUT="$(bash "$IMPACT" VR-3 "$P")"
grep -q "verified by:  nothing — unverified" <<<"$OUT" && ok "impact.sh says when a requirement is unverified" || bad "impact unverified" "$OUT"

echo ""
echo "$PASS passed, $FAIL failed"
[ "$FAIL" -eq 0 ]
