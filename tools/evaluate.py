#!/usr/bin/env python3
"""evaluate.py — Causeway's reference evaluator. A slice of the gate, not all of it.

    python3 tools/evaluate.py [project-dir] [--date YYYY-MM-DD] [--json] [--advisory]
                              [--gate-config PATH] [--base REF] [--receipt]
    python3 tools/evaluate.py --coverage [project-dir]
    python3 tools/evaluate.py --conform [--standard DIR]

Reads the gate contract this copy of the standard ships (gate/checks.json,
gate/profiles.json, the Decision Spine) and evaluates a project against the checks
it implements:

    standard-currency  named-approvers  dependency-provenance  composition-state
    install-scripts    shortform-closure  oneway-closure  class-scoped-closure
    secrets-scan       waiver-expiry  waiver-horizon-60d  as-built-notification
    adoption-horizon-60d  dr-plan-of-record  ao-signature-sa510
    sbom-drift         known-vulnerabilities  static-analysis  contract-tests
    tests-with-source  model-change-record  baseline-signed  trace-closure

The first five are the Phase 1 conformance slice; the three closure checks say how
much of the spine a system has actually closed. The last seven (ADR 0071) read
nothing but the repository and the optional per-system ato-gate.json (project root,
or --gate-config PATH). The five after them (ADR 0072) read a report the project's
CI writes before the run, each under evidence/ unless ato-gate.json paths says
otherwise:

    sbom.json + sbom-baseline.json   CycloneDX or SPDX JSON        sbom-drift
    vulnerabilities.json             {"generated", "sources", "matches": [{component,
                                     version, advisory, severity, first_seen?,
                                     known_exploited?: {list, due}}]}
                                                                   known-vulnerabilities
    static-analysis.sarif            SARIF 2.1.0                   static-analysis
    contract-tests/*.xml             JUnit XML                     contract-tests

tests-with-source diffs HEAD against --base REF (or origin/$GITHUB_BASE_REF on a
pull request). A report that is not there is unsupported, never a pass.
model-change-record and baseline-signed (ADR 0074) read baselines/ and changes/,
the version of record ADR 0073 defines, through tools/baseline.py beside this file;
the first diffs against the same base, and both are not applicable until a
project writes baselines/governed.json or publishes a baseline. trace-closure
(ADR 0075) reads requirement short names, satisfy and verify in the project's
SysML v2 text through tools/trace.py; a requirement left open on purpose needs a
live ato-gate.json exclusion listing its ID under requirements.
--receipt writes the gate-configuration.md §7 receipt to evidence/sbom-runs/, and
known-vulnerabilities reads earlier receipts for the date a match was first seen.
--conform runs every fixture in conformance/expectations.json and fails on any
difference.

The closure checks apply the adoption horizon: a row a later spine revision added,
still inside its deadline (gate/profiles.json spine_history gives the release
dates), is a finding and not a block. secrets-scan imports tools/scan-secrets.py
from beside this file and reads suppressions from the project's own
tools/secret-scan-allow.json. ao-signature-sa510 reads approver.signed (a date) on
the ADR closing SA-5.10, beside a name and the role AO.

Every other check in gate/checks.json is reported `unsupported` wherever its
profile cell is not `skip`, never `pass`: a check this file cannot run has found
nothing, and saying so is the contract (gate-configuration.md §11). That is also
why a full run on a real project at G1 and above usually exits 4 — required checks
it cannot execute. Use --advisory in CI during a warn cycle; it prints the same
report and exits 0.

What this is not: a conforming engine for the whole contract, an evidence store,
or a receipt signer. The receipt it writes is unsigned. Build DNA open item 12
records what it does not do yet. ADRs 0063, 0071 and 0072.

Exit codes are the gate's (gate-configuration.md §8): 0 pass · 1 blocking check
failed · 2 expired waiver · 4 configuration error or a required check that could
not be executed. Precedence 4 > 3 > 2 > 1 > 0. --conform exits 0 when every
fixture matches and 1 otherwise.
"""
from __future__ import annotations

import json
import os
import re
import sys
from datetime import date
from pathlib import Path

IMPLEMENTED = (
    "standard-currency", "named-approvers", "dependency-provenance",
    "composition-state", "install-scripts",
    "shortform-closure", "oneway-closure", "class-scoped-closure",
    "secrets-scan", "waiver-expiry", "waiver-horizon-60d", "as-built-notification",
    "adoption-horizon-60d", "dr-plan-of-record", "ao-signature-sa510",
    "sbom-drift", "known-vulnerabilities", "static-analysis", "contract-tests",
    "tests-with-source",
)
SKIP_DIRS = {".git", "node_modules", "target", "vendor", ".venv", "venv",
             "__pycache__", ".causeway", "dist", "build"}


class ConfigError(Exception):
    """The run cannot be configured: gate exit 4."""


# ── The standard ─────────────────────────────────────────────────────────────

def load_standard(root: Path) -> dict:
    checks = json.loads((root / "gate/checks.json").read_text(encoding="utf-8"))
    profiles = json.loads((root / "gate/profiles.json").read_text(encoding="utf-8"))
    spine = (root / "skills/decision-spine/reference/spine.md").read_text(encoding="utf-8")
    tables = spine.split("## SA-1 · ", 1)
    tables = tables[1].split("## The one-way doors", 1)[0] if len(tables) > 1 else ""
    row_re = re.compile(
        r"^\|\s*(SA-\d+\.\d+)\s*(†)?\s*\|[^|]*\|[^|]*\|\s*([YN])\s*\|\s*(C1(?:[–-]C[23])?)\s*(◇)?\s*\|",
        re.MULTILINE)
    # A ◇ row is conditional (spine v0.9): owed only when the condition
    # profiles.json names for it holds. SA-10's is a declared engineering model,
    # SA-11's declared hardware design files (ADR 0079).
    conditions = {}
    for cond in profiles.get("conditional_rows", {}).get("conditions", []):
        for r in cond.get("rows", []):
            conditions[r] = cond
    rows = {}
    for rid, dagger, one_way, applies, diamond in row_re.findall(tables):
        top = {"C1": 1, "C1–C2": 2, "C1-C2": 2, "C1–C3": 3, "C1-C3": 3}[applies]
        if bool(diamond) != (rid in conditions):
            raise ConfigError(f"spine row {rid} and profiles.json conditional_rows disagree "
                              "about whether it is conditional")
        rows[rid] = {"one_way": one_way == "Y", "named": bool(dagger),
                     "short_form": top == 3, "applies_to": top,
                     "condition": conditions[rid]["id"] if diamond else None}
    if not rows:
        raise ConfigError("the vendored Decision Spine has no row table this file can read")
    return {
        "checks": {c["id"]: c for c in checks["checks"]},
        "order": [c["id"] for c in checks["checks"]],
        "cells": {c["id"]: c for c in profiles["checks"]},
        "matrix": profiles["resolution"]["matrix"],
        "default_class": profiles["resolution"]["default_criticality_class"],
        "spine_version": profiles["spine_version"],
        "named_rows": profiles["named_approver_rows"],
        "rows": rows,
        "history": (profiles.get("spine_history") or {}).get("versions") or [],
    }


# ── The project ──────────────────────────────────────────────────────────────

def parse_frontmatter(text: str) -> dict:
    """Enough YAML for ADR frontmatter: scalars, [lists], nested mappings.

    Values stay strings, so adr: "0010" is never read as octal 8 — the bug the
    adr-identifier-boundary fixture exists for. A bare top-level `key:` is an
    empty mapping; a bare nested `key:` with nothing under it is an empty
    string, which is how a template's blank `name:` reads. Nesting goes as deep
    as the indentation does, because as_built.notified.name is three levels.
    """
    if not text.startswith("---\n"):
        raise ValueError("no frontmatter")
    end = text.find("\n---", 4)
    if end < 0:
        raise ValueError("unterminated frontmatter")
    out: dict = {}
    stack: list[tuple[int, dict]] = [(-1, out)]
    opened: list[tuple[dict, str]] = []      # nested bare keys, emptied to "" if childless
    for raw in text[4:end].splitlines():
        line = re.sub(r"\s+#.*$", "", raw)
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        indent = len(line) - len(line.lstrip())
        m = re.match(r"^\s*([A-Za-z_][\w-]*):\s*(.*)$", line)
        if not m:
            continue
        key, val = m.group(1), m.group(2).strip()
        while len(stack) > 1 and stack[-1][0] >= indent:
            stack.pop()
        target = stack[-1][1]
        if val == "":
            target[key] = {}
            stack.append((indent, target[key]))
            if indent:
                opened.append((target, key))
        elif val.startswith("[") and val.endswith("]"):
            target[key] = [v.strip().strip('"\'') for v in val[1:-1].split(",") if v.strip()]
        else:
            target[key] = val.strip('"\'')
    for parent, key in reversed(opened):
        if parent.get(key) == {}:
            parent[key] = ""
    return out


def read_adrs(project: Path) -> tuple[list[dict], list[str]]:
    adrs, unreadable = [], []
    d = project / "decisions"
    if not d.is_dir():
        return adrs, unreadable
    for p in sorted(d.glob("[0-9]*.md")):
        try:
            fm = parse_frontmatter(p.read_bytes().decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            unreadable.append(p.name)
            continue
        fm["_file"] = p.name
        rows = fm.get("spine_rows")
        fm["spine_rows"] = rows if isinstance(rows, list) else []
        adrs.append(fm)
    return adrs, unreadable


def read_system(project: Path) -> dict:
    p = project / "system.json"
    if not p.is_file():
        raise ConfigError("no system.json: the profile cannot be resolved")
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        raise ConfigError(f"system.json is not JSON: {e}")


def resolve_profile(std: dict, system: dict) -> tuple[str, str, str]:
    tier = system.get("tier")
    if tier not in std["matrix"]:
        raise ConfigError(f"system.json tier is {tier!r}; the profile cannot be derived")
    klass = system.get("criticality_class") or std["default_class"]
    if klass not in std["matrix"][tier]:
        raise ConfigError(f"system.json criticality_class is {klass!r}")
    return tier, klass, std["matrix"][tier][klass]


def walk(project: Path):
    for dirpath, dirnames, filenames in os.walk(project):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for f in filenames:
            yield Path(dirpath) / f


def read_gate_config(project: Path, path: Path | None = None) -> dict:
    """The per-system ato-gate.json (gate-configuration.md §6), or {} when there
    is none. It lives wherever the organization keeps it; this file looks at the
    project root unless --gate-config names it."""
    p = path or project / "ato-gate.json"
    if not p.is_file():
        if path:
            raise ConfigError(f"--gate-config {p} does not exist")
        return {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        raise ConfigError(f"{p.name} is not JSON: {e}")
    if not isinstance(data, dict):
        raise ConfigError(f"{p.name} is not a JSON object")
    return data


def as_date(value) -> date | None:
    try:
        return date.fromisoformat(str(value).strip())
    except ValueError:
        return None


def vkey(v) -> tuple:
    """A spine version as a sortable tuple: "0.10" sorts after "0.9"."""
    try:
        return tuple(int(x) for x in str(v).split("."))
    except ValueError:
        return ()


# ── Checks. Each returns (outcome, evidence); outcome is pass, fail, error,
#    not_applicable or unsupported, before the profile cell is applied. ────────

def check_standard_currency(ctx):
    lock = ctx["project"] / ".causeway-lock"
    if not lock.is_file():
        return "error", {"reason": "no .causeway-lock"}
    fields = dict(l.split("=", 1) for l in lock.read_text(encoding="utf-8").splitlines() if "=" in l)
    if "released" not in fields:
        raise ConfigError(".causeway-lock has no released= line; re-sync writes it")
    try:
        released = date.fromisoformat(fields["released"].strip())
    except ValueError:
        raise ConfigError(f".causeway-lock released= is not a date: {fields['released']!r}")
    threshold = ctx["std"]["checks"]["standard-currency"]["thresholds"]["finding_after_days"]
    age = (ctx["today"] - released).days
    ev = {"pinned_version": fields.get("version"), "released": released.isoformat(),
          "standard_age_days": age, "threshold_days": threshold}
    return ("fail" if age > threshold else "pass"), ev


def check_named_approvers(ctx):
    if ctx["unreadable"]:
        return "error", {"unreadable_adrs": ctx["unreadable"]}
    named = set(ctx["std"]["named_rows"])
    required, with_name, missing = set(), set(), set()
    for a in ctx["adrs"]:
        if a.get("status") != "Accepted":
            continue
        for r in named & set(a["spine_rows"]):
            required.add(r)
            ap = a.get("approver") if isinstance(a.get("approver"), dict) else {}
            if (ap.get("name") or "").strip() and (ap.get("role") or "").strip():
                with_name.add(r)
            else:
                missing.add(r)
    missing -= with_name
    ev = {"rows_required": sorted(required), "rows_with_approver": sorted(with_name),
          "missing_rows": sorted(missing)}
    return ("fail" if missing else "pass"), ev


FLOATING = re.compile(r"^\s*(?:[\^~*xX><]|latest$|next$|.*\|\||.*\s-\s|.*\.x\b|.*\.\*)")


def check_dependency_provenance(ctx):
    found, without_lock, no_integrity, floating, unsupported = set(), [], [], [], []
    project = ctx["project"]
    for f in walk(project):
        rel = f.relative_to(project).as_posix()
        here = f.parent
        if f.name == "package.json":
            try:
                pkg = json.loads(f.read_text(encoding="utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                return "error", {"unreadable_manifest": rel}
            deps = {}
            for k in ("dependencies", "devDependencies", "optionalDependencies"):
                deps.update(pkg.get(k) or {})
            if not deps:
                continue
            found.add("npm")
            lock = next((here / n for n in ("package-lock.json", "npm-shrinkwrap.json",
                                            "yarn.lock", "pnpm-lock.yaml") if (here / n).is_file()), None)
            if lock is None:
                without_lock.append(rel)
                floating += [f"{n}@{v}" for n, v in sorted(deps.items()) if FLOATING.match(str(v))]
            elif lock.name in ("package-lock.json", "npm-shrinkwrap.json"):
                data = json.loads(lock.read_text(encoding="utf-8"))
                for name, entry in (data.get("packages") or {}).items():
                    if name and entry.get("resolved") and not entry.get("integrity"):
                        no_integrity.append(f"{lock.relative_to(project).as_posix()}:{name}")
        elif f.name == "Cargo.toml":
            found.add("cargo")
            if not any((p / "Cargo.lock").is_file() for p in [here, *here.parents] if project in [p, *p.parents]):
                without_lock.append(rel)
        elif f.name == "go.mod":
            found.add("go")
            if not (here / "go.sum").is_file():
                without_lock.append(rel)
        elif f.name in ("pyproject.toml", "requirements.txt"):
            found.add("pypi")
            if not any((here / n).is_file() for n in ("uv.lock", "poetry.lock", "pdm.lock", "Pipfile.lock")) \
               and not (f.name == "requirements.txt" and "--hash=" in f.read_text(encoding="utf-8", errors="replace")):
                without_lock.append(rel)
        elif f.name in ("pom.xml", "build.gradle", "build.gradle.kts") or f.suffix == ".csproj":
            unsupported.append(rel)
    ev = {"ecosystems_found": sorted(found), "manifests_without_lock": sorted(without_lock),
          "entries_without_integrity": sorted(no_integrity), "floating_ranges": sorted(floating)}
    if unsupported:
        ev["manifests_not_read"] = sorted(unsupported)
    if without_lock or no_integrity or floating:
        return "fail", ev
    if unsupported:
        return "unsupported", ev
    return ("pass" if found else "not_applicable"), ev


BOOTSTRAP = re.compile(r"(curl|wget)\b[^|\n]*\|\s*(sudo\s+)?(ba|z|da)?sh\b")
NPM_INSTALL = re.compile(r"\b(npm\s+(ci|install|i)\b|yarn(\s+install)?\s*$|yarn\s+install\b|pnpm\s+(install|i)\b)")


def check_install_scripts(ctx):
    project = ctx["project"]
    ecosystems, config_v, invoke_v, bootstrap, unsupported = set(), [], [], [], []
    npm_dirs = []
    for f in walk(project):
        if f.name == "package.json":
            ecosystems.add("npm")
            npm_dirs.append(f.parent)
        elif f.name in ("pyproject.toml", "requirements.txt", "setup.py"):
            unsupported.append("pypi")
        elif f.name == "Cargo.toml":
            unsupported.append("cargo")
    steps = []
    wf = project / ".github" / "workflows"
    if wf.is_dir():
        steps += sorted(p for p in wf.iterdir() if p.suffix in (".yml", ".yaml"))
    for extra in ("Makefile", "Dockerfile"):
        if (project / extra).is_file():
            steps.append(project / extra)
    for s in steps:
        text = s.read_text(encoding="utf-8", errors="replace")
        rel = s.relative_to(project).as_posix()
        if BOOTSTRAP.search(text):
            bootstrap.append(rel)
        if "npm" in ecosystems:
            for line in text.splitlines():
                if NPM_INSTALL.search(line) and "--ignore-scripts" not in line:
                    invoke_v.append(rel)
                    break
    # ignore-scripts=true in a committed .npmrc beside the package, or above it.
    for d in npm_dirs:
        chain = [d, *(p for p in d.parents if project in (p, *p.parents))]
        if not any(re.search(r"^\s*ignore-scripts\s*=\s*true\s*$",
                             (c / ".npmrc").read_text(encoding="utf-8", errors="replace"), re.MULTILINE)
                   for c in chain if (c / ".npmrc").is_file()):
            config_v.append((d / ".npmrc").relative_to(project).as_posix())
    ev = {"ecosystems_found": sorted(ecosystems | set(unsupported)),
          "config_violations": sorted(config_v), "invocation_violations": sorted(set(invoke_v)),
          "unverified_bootstrap_sites": sorted(set(bootstrap))}
    if unsupported:
        ev["ecosystems_not_read"] = sorted(set(unsupported))
    if config_v or invoke_v or bootstrap:
        return "fail", ev
    if unsupported:
        return "unsupported", ev
    return ("pass" if ecosystems else "not_applicable"), ev


def check_composition_state(ctx):
    valid = ctx["std"]["checks"]["composition-state"]["valid_values"]
    declared = ctx["system"].get("composition-state", ctx["system"].get("composition_state"))
    ev = {"declared_state": declared, "valid_values": valid}
    return ("pass" if declared in valid else "fail"), ev


def waiver_state(ctx) -> tuple[set, set]:
    """Rows under a live waiver, and rows whose waiver has expired or names no
    valid expiry. A waiver live through its expiry date, so one that expires
    today still holds today."""
    live, expired = set(), set()
    for a in ctx["adrs"]:
        if a.get("status") != "Waived":
            continue
        w = a.get("waiver") if isinstance(a.get("waiver"), dict) else {}
        exp = as_date(w.get("expires", ""))
        (live if exp and exp >= ctx["today"] else expired).update(a["spine_rows"])
    return live, expired


def adoption(ctx):
    """The adoption-horizon arithmetic, gate-configuration.md §4.

    Returns ("none", {}) when nothing is newly owed: no closed_against (no grace,
    the strict default) or a closed_against at or past the vendored spine.
    Returns ("ok", {row: deadline}) for rows added after closed_against, whether
    or not their deadline has passed. Returns ("unsupported", reason) when the
    spine history in profiles.json cannot resolve the versions involved.
    """
    std = ctx["std"]
    closed = (ctx["system"].get("spine") or {}).get("closed_against")
    applies = std["spine_version"]
    if not closed or vkey(closed) >= vkey(applies):
        return "none", {}
    known = {str(v["version"]): v for v in std["history"]}
    if str(closed) not in known or applies not in known:
        return "unsupported", (
            f"system.json closes against spine {closed}; profiles.json spine_history "
            f"does not record spine {closed if str(closed) not in known else applies}, "
            "so which rows it added cannot be resolved")
    deadlines = {}
    for v in std["history"]:
        if not (vkey(closed) < vkey(v["version"]) <= vkey(applies)) or not v["added"]:
            continue
        released = as_date(v.get("released") or "")
        if released is None:
            return "unsupported", (f"spine {v['version']} added rows but profiles.json "
                                   "spine_history gives no release date to start the clock")
        for r in v["added"]:
            meta = std["rows"].get(r, {})
            days = 180 if meta.get("one_way") or ctx["klass"] == "C1" else 365
            deadlines[r] = released.fromordinal(released.toordinal() + days)
    return "ok", deadlines


GOVERNS_KINDS = {"system-model", "hardware-design"}


def governs(project: Path):
    """What baselines/governed.json says the project governs (ADR 0079), or None
    when there is no such file. `governs` absent means a system model, which is
    what every governed.json written before ADR 0079 meant. A file that cannot be
    read, or a `governs` that is not a non-empty list of known kinds, owes both
    sections: the strict default, so a malformed declaration never narrows scope."""
    p = project / "baselines" / "governed.json"
    if not p.is_file():
        return None
    try:
        g = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return set(GOVERNS_KINDS)
    if not isinstance(g, dict):
        return set(GOVERNS_KINDS)
    if "governs" not in g:
        return {"system-model"}
    kinds = g["governs"]
    if (not isinstance(kinds, list) or not kinds
            or not all(isinstance(k, str) and k in GOVERNS_KINDS for k in kinds)):
        return set(GOVERNS_KINDS)
    return set(kinds)


def condition_holds(ctx, meta) -> bool:
    """A conditional (◇) row is owed only when its condition holds, and the
    condition is read from the tree, never asserted in system.json. SA-10's,
    engineering-model, holds when baselines/governed.json governs a system model
    (ADR 0076); SA-11's, hardware-design, when it governs hardware design files
    (ADR 0079)."""
    cond = meta.get("condition")
    if not cond:
        return True
    if cond in ("engineering-model", "hardware-design"):
        kinds = governs(ctx["project"])
        if kinds is None:
            return False
        return ("system-model" if cond == "engineering-model" else cond) in kinds
    return True   # an unknown condition is owed: the strict default


def closure(ctx, selector):
    std = ctx["std"]
    if ctx["unreadable"]:
        return "error", {"unreadable_adrs": ctx["unreadable"]}
    in_scope = sorted(r for r, meta in std["rows"].items()
                      if selector(meta) and condition_holds(ctx, meta))
    closed = set()
    for a in ctx["adrs"]:
        if a.get("status") == "Accepted":
            closed |= set(a["spine_rows"])
    waived, expired = waiver_state(ctx)
    unclosed = [r for r in in_scope if r not in closed and r not in waived]
    state, deadlines = adoption(ctx)
    in_adoption = sorted(r for r in unclosed
                         if state == "ok" and r in deadlines and deadlines[r] >= ctx["today"])
    open_rows = [r for r in unclosed if r not in in_adoption]
    ev = {"criticality_class": ctx["klass"], "rows_in_scope": len(in_scope),
          "rows_closed": sum(1 for r in in_scope if r in closed),
          "rows_waived": sorted(r for r in in_scope if r in waived and r not in closed),
          "rows_in_adoption": in_adoption, "open_rows": open_rows}
    if in_adoption:
        ev["adoption_deadlines"] = {r: deadlines[r].isoformat() for r in in_adoption}
    if state == "unsupported":
        ev["reason"] = deadlines
        return "unsupported", ev
    if any(r in expired for r in open_rows):
        ev["expired_waivers"] = sorted(r for r in open_rows if r in expired)
    if open_rows:
        return "fail", ev
    if in_adoption:
        # Unclosed, but every such row is inside its horizon: a finding, which
        # the adoption-horizon modifier keeps from blocking (profiles.json).
        ev["downgraded_by"] = "adoption-horizon"
        return "fail", ev
    return ("waived" if ev["rows_waived"] else "pass"), ev


def check_adoption_horizon(ctx):
    if not (ctx["system"].get("spine") or {}).get("closed_against"):
        return "not_applicable", {"reason": "system.json records no spine.closed_against, "
                                            "so there is no grace to expire"}
    if ctx["unreadable"]:
        return "error", {"unreadable_adrs": ctx["unreadable"]}
    state, deadlines = adoption(ctx)
    if state == "unsupported":
        return "unsupported", {"reason": deadlines}
    order = {"C1": 1, "C2": 2, "C3": 3}[ctx["klass"]]
    closed = {r for a in ctx["adrs"] if a.get("status") == "Accepted" for r in a["spine_rows"]}
    waived, _ = waiver_state(ctx)
    today, horizon = ctx["today"], 60
    pending = sorted(r for r, d in deadlines.items()
                     if d >= today and r not in closed and r not in waived
                     and ctx["std"]["rows"].get(r, {}).get("applies_to", 0) >= order
                     and condition_holds(ctx, ctx["std"]["rows"].get(r, {})))
    expiring = [r for r in pending if (deadlines[r] - today).days <= horizon]
    ev = {"rows_in_adoption": pending, "adoption_expiring_60d": len(expiring),
          "expiring_rows": expiring, "horizon_days": horizon}
    if pending:
        ev["adoption_deadlines"] = {r: deadlines[r].isoformat() for r in pending}
    return ("fail" if expiring else "pass"), ev


def dated_items(ctx):
    """Every waiver ADR and every ato-gate.json exclusion, as (id, expiry or None)."""
    items = []
    for a in ctx["adrs"]:
        if a.get("status") == "Waived":
            w = a.get("waiver") if isinstance(a.get("waiver"), dict) else {}
            items.append(("waiver", f"ADR {a.get('adr', a['_file'])}", as_date(w.get("expires", ""))))
    excl = ctx["gate"].get("exclusions", [])
    if not isinstance(excl, list):
        raise ConfigError("ato-gate.json exclusions is not a list")
    for i, e in enumerate(excl):
        e = e if isinstance(e, dict) else {}
        items.append(("exclusion", f"exclusion {e.get('check', i)}", as_date(e.get("expires", ""))))
    return items


def check_waiver_expiry(ctx):
    if ctx["unreadable"]:
        return "error", {"unreadable_adrs": ctx["unreadable"]}
    items = dated_items(ctx)
    expired = [(k, i, d) for k, i, d in items if d is None or d < ctx["today"]]
    ev = {"waivers_total": sum(1 for k, _, _ in items if k == "waiver"),
          "waivers_expired": sum(1 for k, _, _ in expired if k == "waiver"),
          "exclusions_expired": sum(1 for k, _, _ in expired if k == "exclusion"),
          "expired_ids": [i for _, i, _ in expired]}
    undated = [i for _, i, d in expired if d is None]
    if undated:
        ev["reason"] = f"no valid expiry, which counts as expired: {', '.join(undated)}"
    return ("fail" if expired else "pass"), ev


def check_waiver_horizon(ctx):
    if ctx["unreadable"]:
        return "error", {"unreadable_adrs": ctx["unreadable"]}
    horizon = (ctx["gate"].get("spine") or {}).get("waiver_horizon_days", 60)
    if not isinstance(horizon, int) or isinstance(horizon, bool) or horizon < 1:
        raise ConfigError(f"ato-gate.json spine.waiver_horizon_days is {horizon!r}")
    soon = [i for _, i, d in dated_items(ctx)
            if d is not None and 0 <= (d - ctx["today"]).days <= horizon]
    ev = {"waivers_expiring_60d": len(soon), "expiring_ids": soon, "horizon_days": horizon}
    return ("fail" if soon else "pass"), ev


def check_as_built_notification(ctx):
    if ctx["unreadable"]:
        return "error", {"unreadable_adrs": ctx["unreadable"]}
    declared, notified, missing = [], [], []
    for a in ctx["adrs"]:
        ab = a.get("as_built") if isinstance(a.get("as_built"), dict) else {}
        if str(ab.get("exposure", "")).strip().lower() != "true":
            continue
        ref = str(a.get("adr") or a["_file"])
        declared.append(ref)
        n = ab.get("notified") if isinstance(ab.get("notified"), dict) else {}
        complete = (str(n.get("name") or "").strip() and str(n.get("role") or "").strip()
                    and as_date(n.get("date", "")) is not None)
        (notified if complete else missing).append(ref)
    ev = {"exposures_declared": declared, "exposures_notified": notified,
          "missing_notification_adrs": missing}
    if not declared:
        return "not_applicable", ev
    return ("fail" if missing else "pass"), ev


POSTURE = re.compile(r"\b(backup[- ](?:and[- ])?restore|active[- ]passive|active[- ]active)\b", re.I)


def check_dr_plan_of_record(ctx):
    if ctx["unreadable"]:
        return "error", {"unreadable_adrs": ctx["unreadable"]}
    closing = [a for a in ctx["adrs"] if a.get("status") == "Accepted" and "SA-7.4" in a["spine_rows"]]
    for a in closing:
        text = (ctx["project"] / "decisions" / a["_file"]).read_text(encoding="utf-8")
        m = POSTURE.search(text)
        if m:
            posture = re.sub(r"[\s-]+", "-", m.group(1).lower()).replace("backup-and-restore", "backup-restore")
            return "pass", {"adr_ref": str(a.get("adr") or a["_file"]), "posture": posture}
    if closing:
        return "fail", {"adr_ref": str(closing[0].get("adr") or closing[0]["_file"]), "posture": None,
                        "reason": "the SA-7.4 ADR names none of backup-restore, active-passive, active-active"}
    waived, _ = waiver_state(ctx)
    if "SA-7.4" in waived:
        return "waived", {"adr_ref": None, "posture": None}
    return "fail", {"adr_ref": None, "posture": None,
                    "reason": "no Accepted ADR closes SA-7.4"}


AO_ROLES = {"ao", "authorizing official"}


def check_ao_signature(ctx):
    if ctx["unreadable"]:
        return "error", {"unreadable_adrs": ctx["unreadable"]}
    closing = [a for a in ctx["adrs"] if a.get("status") == "Accepted" and "SA-5.10" in a["spine_rows"]]
    if not closing:
        return "not_applicable", {"adr_ref": None, "reason": "no Accepted ADR closes SA-5.10; "
                                  "the closure checks report the open row"}
    a = closing[-1]
    ap = a.get("approver") if isinstance(a.get("approver"), dict) else {}
    name, role = str(ap.get("name") or "").strip(), str(ap.get("role") or "").strip()
    signed = as_date(ap.get("signed", ""))
    ev = {"adr_ref": str(a.get("adr") or a["_file"]), "approver_name": name or None,
          "approver_role": role or None, "signed": signed.isoformat() if signed else None}
    problems = []
    if not name:
        problems.append("no approver name")
    if role.lower() not in AO_ROLES:
        problems.append(f"approver role is {role or 'empty'!r}, not AO")
    if signed is None:
        problems.append("no approver.signed date")
    elif signed > ctx["today"]:
        problems.append("approver.signed is in the future")
    want = ((ctx["gate"].get("named_approvers") or {}).get("SA-5.10") or {}).get("name")
    if want and name and want.strip() != name:
        problems.append(f"ato-gate.json names {want!r} as the SA-5.10 approver")
    if problems:
        ev["reason"] = "; ".join(problems)
    return ("fail" if problems else "pass"), ev


def check_secrets_scan(ctx):
    scanner = Path(__file__).resolve().parent / "scan-secrets.py"
    if not scanner.is_file():
        return "unsupported", {"reason": "tools/scan-secrets.py is not beside evaluate.py"}
    import importlib.util
    sys.dont_write_bytecode = True     # never leave a __pycache__ in the project
    spec = importlib.util.spec_from_file_location("causeway_scan_secrets", scanner)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    project = ctx["project"]
    allow, errors = mod.load_allow(project / "tools" / "secret-scan-allow.json")
    if errors:
        return "error", {"reason": "; ".join(errors)}
    files = mod.tree_files(project)
    found = mod.scan_tree(project)
    used, open_ = set(), []
    for f in found:
        hit = next((i for i, a in enumerate(allow)
                    if (a["rule"], a["path"], a["fingerprint"]) == (f["rule"], f["path"], f["fingerprint"])), None)
        if hit is None:
            open_.append(f)
        else:
            used.add(hit)
    # The fingerprint is printed, never the text: a log that repeats a secret leaks it twice.
    ev = {"files_scanned": len(files),
          "findings": [f"{f['rule']} {f['where']} {f['fingerprint'][:16]}" for f in open_],
          "rule_ids": sorted({f["rule"] for f in open_}), "suppressed": len(used)}
    stale = [f"{a['rule']} {a['path']}" for i, a in enumerate(allow) if i not in used]
    if stale:
        ev["stale_suppressions"] = stale
    return ("fail" if open_ else "pass"), ev


# ── Group B: checks that read a report the project's CI produces (ADR 0072).
#    Each report sits under the evidence directory (default evidence/, or
#    ato-gate.json paths.evidence) at a default name, or wherever
#    ato-gate.json paths.<key> says. A report that is not there is
#    `unsupported`, never a pass: an engine that cannot read it found nothing. ──

REPORT_DEFAULTS = {
    "sbom": "sbom.json",
    "sbom_baseline": "sbom-baseline.json",
    "vuln_report": "vulnerabilities.json",
    "sast_report": "static-analysis.sarif",
    "contract_results": "contract-tests",
}


def evidence_dir(ctx) -> Path:
    rel = (ctx["gate"].get("paths") or {}).get("evidence", "evidence")
    return ctx["project"] / str(rel)


def report_path(ctx, key: str) -> Path:
    paths = ctx["gate"].get("paths") or {}
    if paths.get(key):
        return ctx["project"] / str(paths[key])
    return evidence_dir(ctx) / REPORT_DEFAULTS[key]


def rel(ctx, p: Path) -> str:
    try:
        return p.relative_to(ctx["project"]).as_posix()
    except ValueError:
        return str(p)


def load_report(ctx, key: str):
    """(data, path) for a JSON report; data is None when it is absent. A report
    that is present and unreadable raises ValueError, which the check turns into
    `error` — something was there, and the check could not read it."""
    p = report_path(ctx, key)
    if not p.is_file():
        return None, p
    try:
        return json.loads(p.read_text(encoding="utf-8")), p
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        raise ValueError(f"{rel(ctx, p)} is not JSON: {e}")


def live_exclusion(ctx, cid: str):
    """The ato-gate.json exclusion covering this check and still inside its
    expiry, or None. Only checks whose waiver_form is gate-exclusion read it."""
    for e in ctx["gate"].get("exclusions") or []:
        if isinstance(e, dict) and e.get("check") == cid:
            exp = as_date(e.get("expires", ""))
            if exp and exp >= ctx["today"]:
                return e
    return None


def excluded(ctx, cid, outcome, ev):
    if outcome == "fail":
        e = live_exclusion(ctx, cid)
        if e:
            ev["excluded_until"] = str(e.get("expires"))
            ev["exclusion_reason"] = str(e.get("reason") or "")
            return "waived", ev
    return outcome, ev


# sbom-drift ------------------------------------------------------------------

def sbom_inventory(doc) -> tuple[str, str, dict]:
    """(format, spec_version, {component key: sorted versions}). The key is the
    purl without its version where there is one, else group/name: what stays the
    same when the version moves. The build's own root component is not counted —
    its version moves every release and is not a dependency change."""
    inv: dict[str, set] = {}

    def add(key, version):
        if key:
            inv.setdefault(key, set()).add(str(version or ""))

    def purl_key(purl):
        return str(purl).split("?", 1)[0].split("#", 1)[0].rsplit("@", 1)[0] if purl else None

    if not isinstance(doc, dict):
        raise ValueError("the SBOM is not a JSON object")
    if doc.get("bomFormat") == "CycloneDX":
        def walk_c(comps):
            for c in comps or []:
                if isinstance(c, dict):
                    key = purl_key(c.get("purl")) or "/".join(
                        x for x in (c.get("group"), c.get("name")) if x)
                    add(key, c.get("version"))
                    walk_c(c.get("components"))
        walk_c(doc.get("components"))
        return "CycloneDX", str(doc.get("specVersion") or ""), {k: sorted(v) for k, v in inv.items()}
    if str(doc.get("spdxVersion", "")).startswith("SPDX-"):
        roots = set(doc.get("documentDescribes") or [])
        for r in doc.get("relationships") or []:
            if isinstance(r, dict) and r.get("relationshipType") == "DESCRIBES":
                roots.add(r.get("relatedSpdxElement"))
        for p in doc.get("packages") or []:
            if not isinstance(p, dict) or p.get("SPDXID") in roots:
                continue
            purl = next((x.get("referenceLocator") for x in p.get("externalRefs") or []
                         if isinstance(x, dict) and x.get("referenceType") == "purl"), None)
            add(purl_key(purl) or p.get("name"), p.get("versionInfo"))
        return "SPDX", str(doc["spdxVersion"]).removeprefix("SPDX-"), {k: sorted(v) for k, v in inv.items()}
    raise ValueError("neither CycloneDX (bomFormat) nor SPDX (spdxVersion) JSON")


def check_sbom_drift(ctx):
    try:
        sbom, sp = load_report(ctx, "sbom")
        base, bp = load_report(ctx, "sbom_baseline")
        if sbom is None or base is None:
            missing = [rel(ctx, p) for d, p in ((sbom, sp), (base, bp)) if d is None]
            return "unsupported", {"reason": f"no {' or '.join(missing)}: write the build's SBOM, "
                                             "and commit the approved baseline, where ato-gate.json paths say"}
        fmt, ver, now = sbom_inventory(sbom)
        _, _, was = sbom_inventory(base)
    except ValueError as e:
        return "error", {"reason": str(e)}
    added = sorted(f"{k}@{','.join(now[k])}" for k in now if k not in was)
    removed = sorted(f"{k}@{','.join(was[k])}" for k in was if k not in now)
    changed = sorted(f"{k}: {','.join(was[k])} -> {','.join(now[k])}"
                     for k in now if k in was and now[k] != was[k])
    ev = {"sbom_format": fmt, "spec_version": ver, "component_count": len(now),
          "drift_added": added, "drift_removed": removed, "drift_changed": changed,
          "sbom": rel(ctx, sp), "baseline": rel(ctx, bp)}
    return ("fail" if added or removed or changed else "pass"), ev


# known-vulnerabilities -------------------------------------------------------

SEVERITY = {"critical": "critical", "high": "high", "moderate": "moderate", "medium": "moderate",
            "low": "low", "negligible": "low", "info": "low", "informational": "low"}


def prior_first_seen(ctx) -> dict:
    """The first-seen date of every match an earlier receipt recorded. The scanner
    does not remember when it first matched; the engine does, from its receipts
    (gate-configuration.md §4, known-vulnerabilities)."""
    seen: dict[str, date] = {}
    runs = evidence_dir(ctx) / "sbom-runs"
    if not runs.is_dir():
        return seen
    for f in sorted(runs.glob("*.json")):
        try:
            r = json.loads(f.read_text(encoding="utf-8"))
            matches = r["checks"]["known-vulnerabilities"]["evidence"].get("matches_seen") or []
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue
        for m in matches:
            d = as_date((m or {}).get("first_seen", "")) if isinstance(m, dict) else None
            if d and m.get("key") and (m["key"] not in seen or d < seen[m["key"]]):
                seen[m["key"]] = d
    return seen


def check_known_vulnerabilities(ctx):
    try:
        rep, rp = load_report(ctx, "vuln_report")
    except ValueError as e:
        return "error", {"reason": str(e)}
    if rep is None:
        return "unsupported", {"reason": f"no {rel(ctx, rp)}: a missing report has not found zero "
                                         "vulnerabilities"}
    if not isinstance(rep, dict) or not isinstance(rep.get("matches"), list):
        return "error", {"reason": f"{rel(ctx, rp)} needs a \"matches\" list (ADR 0072 gives the shape)"}
    spec = ctx["std"]["checks"]["known-vulnerabilities"]["thresholds"]["window_days"]
    windows, ignored = dict(spec), []
    for sev, days in (ctx["gate"].get("vulnerability_windows") or {}).items():
        if sev in windows and isinstance(days, int) and not isinstance(days, bool) and days > 0:
            if days <= windows[sev]:
                windows[sev] = days
            else:
                ignored.append(f"{sev} {days}d is longer than {windows[sev]}d; lengthening is a waiver ADR")
    history, today = prior_first_seen(ctx), ctx["today"]
    by_sev = {s: 0 for s in windows}
    past, kev, seen, ages, unrated = [], [], [], [], []
    for m in rep["matches"]:
        if not isinstance(m, dict):
            return "error", {"reason": f"{rel(ctx, rp)}: a match is not an object"}
        comp = f"{m.get('component', '?')}@{m.get('version', '?')}"
        adv = str(m.get("advisory") or "?")
        key = f"{comp} {adv}"
        raw = str(m.get("severity") or "").strip().lower()
        sev = SEVERITY.get(raw)
        if sev is None:
            sev = "critical"              # an unrated match gets the shortest window
            unrated.append(key)
        by_sev[sev] += 1
        first = as_date(m.get("first_seen", "")) or history.get(key) or today
        first = min(first, history.get(key, first))
        seen.append({"key": key, "first_seen": first.isoformat()})
        deadline = first.fromordinal(first.toordinal() + windows[sev])
        ke = m.get("known_exploited")
        if isinstance(ke, dict):
            due = as_date(ke.get("due", ""))
            kev.append(key)
            if due and due < deadline:
                deadline = due
        age = (today - first).days
        ages.append(age)
        if today > deadline:
            past.append(f"{key} ({sev}, open {age}d, due {deadline.isoformat()})")
    ev = {"advisory_sources": rep.get("sources") or [], "report_generated": rep.get("generated"),
          "findings_by_severity": by_sev, "past_window": past, "known_exploited": kev,
          "oldest_open_days": max(ages) if ages else 0, "windows_applied": windows,
          "matches_seen": seen, "report": rel(ctx, rp)}
    if ignored:
        ev["windows_not_lengthened"] = ignored
    if unrated:
        ev["unrated_as_critical"] = unrated
    return ("fail" if past else "pass"), ev


# static-analysis -------------------------------------------------------------

def check_static_analysis(ctx):
    p = report_path(ctx, "sast_report")
    if not p.is_file():
        return "unsupported", {"reason": f"no {rel(ctx, p)} (SARIF 2.1.0 from the system's analyzer)"}
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        return "error", {"reason": f"{rel(ctx, p)} is not JSON: {e}"}
    if not isinstance(doc, dict) or doc.get("version") != "2.1.0" or not isinstance(doc.get("runs"), list):
        return "error", {"reason": f"{rel(ctx, p)} is not SARIF 2.1.0"}
    analyzers, rules_run = [], 0
    levels = {"error": 0, "warning": 0, "note": 0, "none": 0}
    unresolved, n_sup, n_unjust = [], 0, 0
    for run in doc["runs"]:
        driver = ((run or {}).get("tool") or {}).get("driver") or {}
        analyzers.append(str(driver.get("name") or "?"))
        rules = driver.get("rules") or []
        rules_run += len(rules)
        defaults = {}
        for i, r in enumerate(rules):
            lvl = ((r or {}).get("defaultConfiguration") or {}).get("level")
            defaults[i] = defaults[r.get("id")] = lvl
        for res in run.get("results") or []:
            if not isinstance(res, dict):
                continue
            if res.get("kind", "fail") != "fail":
                level = "none"           # pass, notApplicable, review... carry no level
            else:
                level = (res.get("level") or defaults.get(res.get("ruleIndex"))
                         or defaults.get(res.get("ruleId")) or "warning")
            levels[level] = levels.get(level, 0) + 1
            sups = [s for s in res.get("suppressions") or []
                    if isinstance(s, dict) and s.get("status", "accepted") == "accepted"]
            n_sup += len(sups)
            n_unjust += sum(1 for s in sups if not str(s.get("justification") or "").strip())
            justified = any(str(s.get("justification") or "").strip() for s in sups)
            if level == "error" and not justified:
                loc = ((res.get("locations") or [{}])[0] or {}).get("physicalLocation") or {}
                where = (loc.get("artifactLocation") or {}).get("uri", "?")
                line = (loc.get("region") or {}).get("startLine")
                unresolved.append(f"{res.get('ruleId', '?')} {where}{':' + str(line) if line else ''}")
    ev = {"analyzers": analyzers, "rules_run": rules_run, "results_by_level": levels,
          "errors_unresolved": unresolved, "suppressions": n_sup,
          "suppressions_without_justification": n_unjust, "report": rel(ctx, p)}
    return ("fail" if unresolved else "pass"), ev


# contract-tests --------------------------------------------------------------

def check_contract_tests(ctx):
    import xml.etree.ElementTree as ET
    p = report_path(ctx, "contract_results")
    files = sorted(p.glob("*.xml")) if p.is_dir() else ([p] if p.is_file() else [])
    if not files:
        return excluded(ctx, "contract-tests", "unsupported",
                        {"reason": f"no JUnit XML at {rel(ctx, p)}: the contract suite's results"})
    suites, red, passed, failed = [], [], 0, 0
    for f in files:
        try:
            root = ET.parse(f).getroot()
        except ET.ParseError as e:
            return "error", {"reason": f"{rel(ctx, f)} is not XML: {e}"}
        for s in ([root] if root.tag == "testsuite" else root.iter("testsuite")):
            n = lambda k: int(float(s.get(k) or 0))
            tests, bad, skip = n("tests"), n("failures") + n("errors"), n("skipped")
            name = s.get("name") or f.stem
            suites.append(name)
            passed += max(tests - bad - skip, 0)
            failed += bad
            if bad:
                red.append(name)
    ev = {"suites": len(suites), "passed": passed, "failed": failed, "consumers": suites,
          "red_suites": red}
    return excluded(ctx, "contract-tests", "fail" if red else "pass", ev)


# tests-with-source -----------------------------------------------------------

SOURCE_EXT = {".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".go", ".rs", ".java", ".kt",
              ".kts", ".scala", ".cs", ".fs", ".vb", ".rb", ".php", ".c", ".cc", ".cpp", ".cxx",
              ".h", ".hpp", ".m", ".mm", ".swift", ".dart", ".ex", ".exs", ".erl", ".clj",
              ".lua", ".pl", ".sh", ".bash", ".ps1", ".sql", ".vue", ".svelte"}
TEST_PATH = re.compile(
    r"(^|/)(tests?|__tests__|spec|specs|testing)/"
    r"|(^|/)test_[^/]+$|_test\.[a-z]+$|\.(test|spec)\.[a-z]+$|(Test|Tests|Spec)\.[a-z]+$")
VENDORED_DIRS = ("vendor/", "node_modules/", "third_party/", "third-party/", ".causeway/")
GENERATED = ("*_pb2.py", "*_pb2_grpc.py", "*.pb.go", "*.generated.*", "*.g.dart", "generated/*",
             "*/generated/*", "gen/*")


def git_out(project: Path, *args: str) -> str | None:
    import subprocess
    try:
        r = subprocess.run(["git", "-C", str(project), *args], capture_output=True, timeout=120)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout.decode("utf-8", "surrogateescape") if r.returncode == 0 else None


def release_state(ctx) -> tuple[str, str]:
    """gate-configuration.md §4: the first release evidence found, ranked. This
    file reads tags; it does not verify a signed statement, so a project whose
    only evidence is one reads pre_release here and the receipt says how."""
    pattern = ((ctx["gate"].get("spine") or {}).get("release_tag_pattern")
               or "^v?[0-9]+\\.[0-9]+\\.[0-9]+")
    out = git_out(ctx["project"], "for-each-ref", "refs/tags", "--format=%(refname:short) %(objecttype)")
    if out is None:
        return "pre_release", "none"
    kinds = [k for name, _, k in (l.partition(" ") for l in out.splitlines()) if re.search(pattern, name)]
    if "tag" in kinds:
        return "released", "annotated-tag"
    if kinds:
        return "released", "lightweight-tag"
    return "pre_release", "none"


def check_tests_with_source(ctx):
    import fnmatch
    base = ctx.get("base")
    lines, early = changeset(ctx, "tests-with-source", "-M")
    if early:
        return early
    lock = ctx["project"] / ".causeway-lock"
    vendored = set()
    if lock.is_file():
        vendored = {m.group(1) for m in re.finditer(r"^[0-9a-f]{64}  (.+)$",
                                                     lock.read_text(encoding="utf-8"), re.M)}
    generated = list(GENERATED) + [str(g) for g in (ctx["gate"].get("paths") or {}).get("generated") or []]

    def neither(path):
        return (path in vendored or path.startswith(VENDORED_DIRS)
                or any(fnmatch.fnmatch(path, g) for g in generated))

    source, tests, deletions, renames = [], [], 0, 0
    for parts in lines:
        status, path = parts[0], parts[-1]
        if neither(path):
            continue
        is_test = bool(TEST_PATH.search(path))
        is_src = not is_test and Path(path).suffix.lower() in SOURCE_EXT
        if is_test:
            if not status.startswith("D"):
                tests.append(path)
            continue
        if not is_src:
            continue
        if status.startswith("D"):
            deletions += 1
        elif status == "R100":
            renames += 1
        else:
            source.append(path)
    rs, proof = release_state(ctx)
    ev = {"base": base, "source_effective": len(source), "source_files": source,
          "test_files": tests, "excluded": {"deletions": deletions, "renames_100": renames},
          "release_state": rs, "release_proof": proof}
    if not source:
        ev.update(verdict="na", reason="all-excluded" if deletions or renames else "no-source")
        return "not_applicable", ev
    if tests:
        ev.update(verdict="pass", reason="tests-changed")
        return "pass", ev
    ev.update(verdict="finding", reason="source-without-tests")
    return excluded(ctx, "tests-with-source", "fail", ev)


def changeset(ctx, cid, *diff_args):
    """The change under evaluation as `git diff --name-status` lines, or a verdict.

    Shared by every check that reads repo-changeset, so each resolves its base the
    same way: --base, else GITHUB_BASE_REF; a base this checkout lacks is
    unsupported when it was implied and an error when the project named it.
    """
    base = ctx.get("base")
    if not base:
        return None, excluded(ctx, cid, "unsupported", {
            "reason": "no base to compare against: pass --base REF (CI on a pull request sets "
                      "GITHUB_BASE_REF, which is read when --base is absent)"})
    if ctx.get("base_implicit") and git_out(ctx["project"], "rev-parse", "--verify", "--quiet",
                                            f"{base}^{{commit}}") is None:
        return None, excluded(ctx, cid, "unsupported", {
            "reason": f"GITHUB_BASE_REF names {base}, which this checkout does not have: "
                      "fetch the base branch (actions/checkout fetch-depth: 0) or pass --base REF"})
    out = git_out(ctx["project"], "diff", "--relative", "--name-status", *diff_args, f"{base}...HEAD")
    if out is None:
        return None, ("error", {"reason": f"git could not diff {base}...HEAD here"})
    return [ln.split("\t") for ln in out.splitlines() if ln.strip()], None


def baseline_tool():
    """tools/baseline.py, loaded from beside this file (ADR 0073), or None."""
    path = Path(__file__).resolve().parent / "baseline.py"
    if not path.is_file():
        return None
    import importlib.util
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("causeway_baseline", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def frontmatter_list(text: str, key: str) -> list[str]:
    """A frontmatter list in either YAML form: `key: [a, b]` or one `- item` per line."""
    fm = parse_frontmatter(text)
    val = fm.get(key)
    if isinstance(val, list):
        return [str(v).strip().strip("\"'") for v in val if str(v).strip()]
    m = re.search(rf"^{re.escape(key)}:[^\n]*\n((?:[ \t]+-[^\n]*\n?)+)", text, re.M)
    if not m:
        return []
    return [ln.split("-", 1)[1].split("#", 1)[0].strip().strip("\"'")
            for ln in m.group(1).splitlines() if ln.strip()]


def check_model_change_record(ctx):
    tool = baseline_tool()
    if tool is None:
        return "unsupported", {"reason": "tools/baseline.py is not beside evaluate.py"}
    project = ctx["project"]
    try:
        gov = tool.read_governed(project)
    except (OSError, ValueError, json.JSONDecodeError) as e:
        return "error", {"reason": f"baselines/governed.json: {e}"}
    if gov is None:
        return "not_applicable", {"reason": "no baselines/governed.json: no governed artifacts declared"}
    lines, early = changeset(ctx, "model-change-record", "--no-renames")
    if early:
        return early
    rec_dir = str(gov["change_records"]).strip("/") + "/"
    governed, records = [], []
    for parts in lines:
        status, path = parts[0], parts[-1]
        if path.startswith(rec_dir) and path.endswith(".md"):
            if not status.startswith("D"):
                records.append(path)
        elif tool.is_governed(path, gov["artifacts"]):
            governed.append(path)
    ev = {"governed_changed": sorted(governed), "change_records": sorted(records),
          "uncovered": [], "records_without_approver": [], "records_without_provenance": {}}
    if not governed:
        ev["reason"] = "no governed file changed"
        return "not_applicable", ev
    covered = set()
    entries = tool.read_register(project)[0] if (project / "baselines" / "PUBLISHED").is_file() else []
    for rec in records:
        text = (project / rec).read_text(encoding="utf-8", errors="replace")
        fm = parse_frontmatter(text)
        approver = fm.get("approver")
        if not (isinstance(approver, dict) and str(approver.get("name") or "").strip()):
            ev["records_without_approver"].append(rec)
        # What made the edit, and from which published bytes (gate 0.12, ADR 0077).
        problems = tool.provenance_problems(fm.get("made_by"), entries)
        if problems:
            ev["records_without_provenance"][rec] = problems
        covered.update(frontmatter_list(text, "artifacts"))
    ev["uncovered"] = sorted(g for g in governed if g not in covered)
    if ev["uncovered"] or ev["records_without_approver"] or ev["records_without_provenance"]:
        return "fail", ev
    return "pass", ev


def check_baseline_signed(ctx):
    tool = baseline_tool()
    if tool is None:
        return "unsupported", {"reason": "tools/baseline.py is not beside evaluate.py"}
    project = ctx["project"]
    if not (project / "baselines" / "PUBLISHED").is_file():
        return "not_applicable", {"reason": "no baselines/PUBLISHED: no baseline published"}
    b = tool.load_baselines(project)
    failures = list(b["failures"])
    base = ctx.get("base")
    if base:
        appended = tool.register_appended_only(project, base)
        if appended:
            failures.extend(appended)
    ev = {"published": [e["id"] for e in b["entries"]],
          "latest": b["entries"][-1]["id"] if b["entries"] else None,
          "signatures": b["signatures"], "failures": failures}
    if not b["entries"] and not failures:
        ev["reason"] = "baselines/PUBLISHED lists no baseline"
        return "not_applicable", ev
    # A project that never wrote its allowed-signers file has not published
    # anything anyone can check: that is the project's finding. An engine with no
    # ssh-keygen has not looked, and says so.
    project_gaps = [u for u in b["unchecked"] if "ssh-keygen" not in u]
    engine_gaps = [u for u in b["unchecked"] if "ssh-keygen" in u]
    failures.extend(f"{u}: signature cannot be checked" for u in project_gaps)
    if failures:
        return "fail", ev
    if engine_gaps:
        ev["reason"] = "ssh-keygen not found: signatures not checked"
        return "unsupported", ev
    return "pass", ev


def check_trace_closure(ctx):
    path = Path(__file__).resolve().parent / "trace.py"
    if not path.is_file():
        return "unsupported", {"reason": "tools/trace.py is not beside evaluate.py"}
    import importlib.util
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("causeway_trace", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    try:
        thread = mod.read_thread(ctx["project"])
    except OSError as e:
        return "error", {"reason": f"could not read the model: {e}"}
    if not thread["requirements"]:
        return "not_applicable", {"reason": f"no requirement with a short name in {len(thread['files'])} "
                                            "SysML v2 file(s)", "requirements": 0}
    ends = mod.open_ends(thread)
    # A requirement left open on purpose is covered by a live exclusion that names
    # it; an exclusion with no list covers nothing, so one stale entry cannot
    # quietly waive every requirement the model will ever add.
    covered, until = set(), {}
    for e in ctx["gate"].get("exclusions") or []:
        if isinstance(e, dict) and e.get("check") == "trace-closure":
            exp = as_date(e.get("expires", ""))
            if exp and exp >= ctx["today"]:
                for rid in e.get("requirements") or []:
                    covered.add(str(rid))
                    until[str(rid)] = str(exp)
    open_ids = set(ends["unsatisfied"]) | set(ends["unverified"]) | set(ends["duplicated"])
    ev = {"requirements": len(thread["requirements"]), "unsatisfied": ends["unsatisfied"],
          "unverified": ends["unverified"], "dangling": [f"{d['kind']} {d['ref']} at {d['at']}"
                                                         for d in ends["dangling"]],
          "duplicated": ends["duplicated"], "waived": sorted(open_ids & covered),
          "model_files": thread["files"]}
    if ev["waived"]:
        ev["waived_until"] = {rid: until[rid] for rid in ev["waived"]}
    if ends["dangling"] or (open_ids - covered):
        return "fail", ev
    if open_ids:
        return "waived", ev
    return "pass", ev


CHECKS = {
    "standard-currency": check_standard_currency,
    "named-approvers": check_named_approvers,
    "dependency-provenance": check_dependency_provenance,
    "composition-state": check_composition_state,
    "install-scripts": check_install_scripts,
    "shortform-closure": lambda c: closure(c, lambda m: m["short_form"]),
    "oneway-closure": lambda c: closure(c, lambda m: m["one_way"]),
    "class-scoped-closure": lambda c: closure(
        c, lambda m: m["applies_to"] >= {"C1": 1, "C2": 2, "C3": 3}[c["klass"]]),
    "secrets-scan": check_secrets_scan,
    "waiver-expiry": check_waiver_expiry,
    "waiver-horizon-60d": check_waiver_horizon,
    "as-built-notification": check_as_built_notification,
    "adoption-horizon-60d": check_adoption_horizon,
    "dr-plan-of-record": check_dr_plan_of_record,
    "ao-signature-sa510": check_ao_signature,
    "sbom-drift": check_sbom_drift,
    "known-vulnerabilities": check_known_vulnerabilities,
    "static-analysis": check_static_analysis,
    "contract-tests": check_contract_tests,
    "tests-with-source": check_tests_with_source,
    "model-change-record": check_model_change_record,
    "baseline-signed": check_baseline_signed,
    "trace-closure": check_trace_closure,
}


# ── Verdicts and exit codes ──────────────────────────────────────────────────

def verdict(outcome: str, cell: str) -> tuple[str, bool]:
    """Apply the profile cell. Returns (verdict, blocks)."""
    if cell == "skip":
        return "not_run", False
    blocking = cell == "block"
    if outcome == "fail":
        return ("fail", True) if blocking else ("advisory", False)
    if outcome in ("error", "unsupported"):
        return outcome, blocking
    return outcome, False


def evaluate(project: Path, std: dict, today: date, scope=None, gate_config: Path | None = None,
             base: str | None = None, base_implicit: bool = False) -> dict:
    report = {"project": str(project), "evaluated_at": today.isoformat(),
              "engine": "causeway-reference-evaluator", "partial": True, "checks": {}}
    codes = []
    try:
        system = read_system(project)
        tier, klass, profile = resolve_profile(std, system)
        gate = read_gate_config(project, gate_config)
    except ConfigError as e:
        report.update(error=str(e), exit_code=4)
        return report
    adrs, unreadable = read_adrs(project)
    ctx = {"project": project, "std": std, "today": today, "system": system,
           "klass": klass, "adrs": adrs, "unreadable": unreadable, "gate": gate, "base": base,
           "base_implicit": base_implicit}
    report.update(tier=tier, criticality_class=klass, profile=profile)
    for cid in (scope or std["order"]):
        cell = std["cells"].get(cid, {}).get(profile, "skip")
        spec = std["checks"][cid]
        if cid in CHECKS:
            try:
                outcome, ev = CHECKS[cid](ctx)
            except ConfigError as e:
                report["checks"][cid] = {"verdict": "error", "evidence": {"reason": str(e)}}
                codes.append(4)
                continue
            except Exception as e:  # a check that crashed found nothing
                outcome, ev = "error", {"reason": f"{type(e).__name__}: {e}"}
        else:
            outcome, ev = "unsupported", {"reason": "not implemented by the reference evaluator"}
        mods = std["cells"].get(cid, {}).get("modifiers", [])
        if cell == "block" and ev.get("downgraded_by") in mods:
            cell = "warn"      # a modifier downgrades block -> warn; it never promotes
        v, blocks = verdict(outcome, cell)
        report["checks"][cid] = {"verdict": v, "cell": cell, "evidence": ev}
        if blocks:
            # An error blocks with 1, never with the check's own 2 or 3: those codes
            # assert a fact (a waiver expired, a governance block) that a check which
            # could not read its input has not established. ADR 0071.
            codes.append(4 if v == "unsupported" else 1 if v == "error" else spec.get("exit_code", 1))
        if v == "fail" and ev.get("expired_waivers"):
            codes.append(2)
    report["release_state"], report["release_proof"] = release_state(ctx)
    report["spine_version"] = std["spine_version"]
    report["spine_closed_against"] = (system.get("spine") or {}).get("closed_against")
    report["exit_code"] = next((c for c in (4, 3, 2, 1) if c in codes), 0)
    return report


# ── Output ───────────────────────────────────────────────────────────────────

def coverage(report: dict, std: dict) -> list[str]:
    out = []
    for cid in ("shortform-closure", "oneway-closure", "class-scoped-closure"):
        c = report["checks"].get(cid)
        if not c:
            continue
        ev = c["evidence"]
        if "rows_in_scope" in ev:
            out.append(f"  {cid:22s} {ev['rows_closed']}/{ev['rows_in_scope']} closed"
                       f"{', ' + str(len(ev['rows_waived'])) + ' waived' if ev['rows_waived'] else ''}"
                       f" · {len(ev['open_rows'])} open  [{c['verdict']}]")
    return out


def human(report: dict, std: dict) -> str:
    if "error" in report:
        return f"configuration error: {report['error']}\nexit 4"
    lines = [f"Causeway reference evaluator — {report['project']}",
             f"  {report['tier']} · {report['criticality_class']} → {report['profile']}"
             f" · evaluated as of {report['evaluated_at']}", ""]
    ran = [c for c in report["checks"] if c in CHECKS]
    lines.append(f"  Implemented here ({len(ran)} of {len(std['order'])} checks):")
    for cid in ran:
        c = report["checks"][cid]
        note = ""
        ev = c["evidence"]
        for k in ("missing_rows", "manifests_without_lock", "floating_ranges",
                  "unverified_bootstrap_sites", "config_violations", "invocation_violations",
                  "rule_ids", "expired_ids", "expiring_ids", "missing_notification_adrs",
                  "rows_in_adoption", "drift_added", "drift_removed", "drift_changed",
                  "past_window", "errors_unresolved", "red_suites"):
            if ev.get(k):
                note += f"  {k}: {', '.join(ev[k])}"
        if "standard_age_days" in ev:
            note += f"  age {ev['standard_age_days']} days"
        if "rows_in_scope" in ev:
            note += f"  {ev['rows_closed']}/{ev['rows_in_scope']} rows closed"
        if ev.get("reason"):
            note += f"  ({ev['reason']})"
        lines.append(f"    {c['verdict']:15s} {cid}{note}")
    rest = [c for c in report["checks"] if c not in CHECKS]
    if rest:
        uns = [c for c in rest if report["checks"][c]["verdict"] == "unsupported"]
        lines += ["", f"  Not implemented here: {len(uns)} reported unsupported, "
                      f"{len(rest) - len(uns)} not run at {report['profile']}."]
    lines += ["", "  This is a partial evaluation. Unsupported is not pass. ADRs 0063, 0071, 0072.",
              f"  exit {report['exit_code']}"]
    return "\n".join(lines)


ENGINE_INPUT_CLASSES = ("system-record", "gate-config", "repo-lock", "repo-decisions", "repo-tree",
                        "repo-manifests", "repo-changeset", "repo-git", "sbom", "baseline",
                        "vuln-report", "sast-report", "ci-results")


def receipt(report: dict, std: dict, std_root: Path, project: Path) -> dict:
    """The §7 receipt, with the §11 fields that make it replayable: the bundle
    digest evaluated against, the engine's name and version, the input classes it
    can supply, and each implemented check's engine_contract. ADR 0072."""
    checks = report["checks"]
    ev = lambda cid: (checks.get(cid) or {}).get("evidence") or {}
    verdict_of = lambda cid: (checks.get(cid) or {}).get("verdict")
    cs = ev("class-scoped-closure")
    lock = project / ".causeway-lock"
    fields = {}
    if lock.is_file():
        fields = dict(l.split("=", 1) for l in lock.read_text(encoding="utf-8").splitlines()
                      if "=" in l and not re.match(r"^[0-9a-f]{64}  ", l))
    manifest = std_root / "bundle" / "manifest.json"
    digest = fields.get("digest")
    if manifest.is_file():
        digest = json.loads(manifest.read_text(encoding="utf-8")).get("digest") or digest
    tws = ev("tests-with-source")
    version_file = std_root / "VERSION"
    return {
        "engine": {"name": report["engine"],
                   "version": version_file.read_text().strip() if version_file.is_file() else None},
        "bundle_digest": digest,
        "pinned_version": fields.get("version"),
        "evaluated_at": report["evaluated_at"],
        "exit_code": report["exit_code"],
        "partial": True,
        "input_classes": list(ENGINE_INPUT_CLASSES),
        "engine_contract": {c: std["checks"][c].get("engine_contract") for c in CHECKS},
        "causeway": {
            "tier": report["tier"],
            "criticality_class": report["criticality_class"],
            "gate_profile": report["profile"],
            "release_state": report.get("release_state"),
            "release_proof": report.get("release_proof"),
            "spine_version": report.get("spine_version"),
            "spine_closed_against": report.get("spine_closed_against"),
            "rows_in_scope": cs.get("rows_in_scope"),
            "rows_closed": cs.get("rows_closed"),
            "rows_waived": len(cs.get("rows_waived") or []),
            "rows_in_adoption": len(cs.get("rows_in_adoption") or []),
            "adoption_expiring_60d": ev("adoption-horizon-60d").get("adoption_expiring_60d"),
            "waivers_expiring_60d": ev("waiver-horizon-60d").get("waivers_expiring_60d"),
            "named_approvers_present": verdict_of("named-approvers") == "pass",
            "standard_age_days": ev("standard-currency").get("standard_age_days"),
            "ta_renewal_count": None,
            "promote_or_sunset": verdict_of("promote-or-sunset"),
            "tests_with_source": {k: tws.get(k) for k in ("verdict", "reason", "source_effective", "excluded")},
        },
        "checks": checks,
    }


def write_receipt(rec: dict, project: Path, gate: dict) -> Path:
    from datetime import datetime, timezone
    out = project / str((gate.get("paths") or {}).get("evidence", "evidence")) / "sbom-runs"
    out.mkdir(parents=True, exist_ok=True)
    stamp = f"{rec['evaluated_at']}T{datetime.now(timezone.utc).strftime('%H%M%S')}Z"
    p, n = out / f"{stamp}.json", 1
    while p.exists():
        n += 1
        p = out / f"{stamp}-{n}.json"
    p.write_text(json.dumps(rec, indent=2) + "\n", encoding="utf-8")
    return p


def conform(std_root: Path) -> int:
    std = load_standard(std_root)
    exp = json.loads((std_root / "conformance/expectations.json").read_text(encoding="utf-8"))
    today = date.fromisoformat(exp["evaluated_at"])
    scope = exp["scope"]["checks"]
    failures = 0
    for fx in exp["fixtures"]:
        rep = evaluate(std_root / "conformance/fixtures" / fx["id"], std, today, scope)
        want, problems = fx["expect"], []
        if rep.get("exit_code") != want["exit_code"]:
            problems.append(f"exit {rep.get('exit_code')}, expected {want['exit_code']}")
        for cid, v in want["checks"].items():
            got = rep["checks"].get(cid, {}).get("verdict")
            if got != v:
                problems.append(f"{cid} {got}, expected {v}")
        for cid, keys in want.get("evidence", {}).items():
            ev = rep["checks"].get(cid, {}).get("evidence", {})
            for k, v in keys.items():
                if ev.get(k) != v:
                    problems.append(f"{cid}.{k} = {ev.get(k)!r}, expected {v!r}")
        for cid, banned in (fx.get("expect", {}).get("must_not") or {}).items():
            if cid.startswith("$"):
                continue
            if rep["checks"].get(cid, {}).get("verdict") in banned:
                problems.append(f"{cid} reported a prohibited verdict")
        res = (fx.get("resolves") or {}).get("profile")
        if res and rep.get("profile") != res:
            problems.append(f"profile {rep.get('profile')}, expected {res}")
        print(f"  {'ok  ' if not problems else 'FAIL'}  {fx['id']}" +
              ("".join(f"\n          {p}" for p in problems)))
        failures += bool(problems)
    print(f"\n  {len(exp['fixtures']) - failures} of {len(exp['fixtures'])} fixtures match "
          f"conformance/expectations.json over {len(scope)} checks")
    return 1 if failures else 0


def main(argv: list[str]) -> int:
    args, opts = [], {}
    it = iter(argv)
    for a in it:
        if a in ("--json", "--advisory", "--coverage", "--conform", "--receipt"):
            opts[a] = True
        elif a in ("--date", "--standard", "--gate-config", "--base"):
            opts[a] = next(it, None)
        elif a in ("-h", "--help"):
            print(__doc__)
            return 0
        else:
            args.append(a)
    here = Path(__file__).resolve().parent.parent
    std_root = Path(opts.get("--standard") or here)
    if opts.get("--conform"):
        return conform(std_root)
    project = Path(args[0] if args else ".").resolve()
    if not opts.get("--standard") and (project / "gate/checks.json").is_file():
        std_root = project
    try:
        std = load_standard(std_root)
    except (OSError, json.JSONDecodeError, ConfigError) as e:
        print(f"cannot read the gate contract under {std_root}: {e}", file=sys.stderr)
        return 4
    today = date.fromisoformat(opts["--date"]) if opts.get("--date") else date.today()
    gc = Path(opts["--gate-config"]).resolve() if opts.get("--gate-config") else None
    base = opts.get("--base") or (f"origin/{os.environ['GITHUB_BASE_REF']}"
                                  if os.environ.get("GITHUB_BASE_REF") else None)
    report = evaluate(project, std, today, gate_config=gc, base=base,
                      base_implicit=bool(base) and not opts.get("--base"))
    if opts.get("--receipt") and "error" not in report:
        written = write_receipt(receipt(report, std, std_root, project), project,
                                read_gate_config(project, gc))
        print(f"receipt: {written}", file=sys.stderr)
    if opts.get("--json"):
        print(json.dumps(report, indent=2))
    elif opts.get("--coverage"):
        if "error" in report:
            print(f"configuration error: {report['error']}")
        else:
            print(f"Spine coverage — {report['tier']} · {report['criticality_class']} → {report['profile']}")
            print("\n".join(coverage(report, std)))
    else:
        print(human(report, std))
    if opts.get("--advisory") or opts.get("--coverage"):
        return 0
    return report.get("exit_code", 4)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
