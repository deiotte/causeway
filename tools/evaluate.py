#!/usr/bin/env python3
"""evaluate.py — Causeway's reference evaluator. A slice of the gate, not all of it.

    python3 tools/evaluate.py [project-dir] [--date YYYY-MM-DD] [--json] [--advisory]
                              [--gate-config PATH]
    python3 tools/evaluate.py --coverage [project-dir]
    python3 tools/evaluate.py --conform [--standard DIR]

Reads the gate contract this copy of the standard ships (gate/checks.json,
gate/profiles.json, the Decision Spine) and evaluates a project against the checks
it implements:

    standard-currency  named-approvers  dependency-provenance  composition-state
    install-scripts    shortform-closure  oneway-closure  class-scoped-closure
    secrets-scan       waiver-expiry  waiver-horizon-60d  as-built-notification
    adoption-horizon-60d  dr-plan-of-record  ao-signature-sa510

The first five are the Phase 1 conformance slice; the three closure checks say how
much of the spine a system has actually closed. The last seven (ADR 0071) read
nothing but the repository and the optional per-system ato-gate.json (project root,
or --gate-config PATH). --conform runs every fixture in conformance/expectations.json
and fails on any difference.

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
or a receipt signer. It writes no receipt. Build DNA open item 12 records what it
does not do yet. ADRs 0063 and 0071.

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
        r"^\|\s*(SA-\d+\.\d+)\s*(†)?\s*\|[^|]*\|[^|]*\|\s*([YN])\s*\|\s*(C1(?:[–-]C[23])?)\s*\|",
        re.MULTILINE)
    rows = {}
    for rid, dagger, one_way, applies in row_re.findall(tables):
        top = {"C1": 1, "C1–C2": 2, "C1-C2": 2, "C1–C3": 3, "C1-C3": 3}[applies]
        rows[rid] = {"one_way": one_way == "Y", "named": bool(dagger),
                     "short_form": top == 3, "applies_to": top}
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


def closure(ctx, selector):
    std = ctx["std"]
    if ctx["unreadable"]:
        return "error", {"unreadable_adrs": ctx["unreadable"]}
    in_scope = sorted(r for r, meta in std["rows"].items() if selector(meta))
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
                     and ctx["std"]["rows"].get(r, {}).get("applies_to", 0) >= order)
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


def evaluate(project: Path, std: dict, today: date, scope=None, gate_config: Path | None = None) -> dict:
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
           "klass": klass, "adrs": adrs, "unreadable": unreadable, "gate": gate}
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
                  "rows_in_adoption"):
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
    lines += ["", "  This is a partial evaluation. Unsupported is not pass. ADRs 0063 and 0071.",
              f"  exit {report['exit_code']}"]
    return "\n".join(lines)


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
        if a in ("--json", "--advisory", "--coverage", "--conform"):
            opts[a] = True
        elif a in ("--date", "--standard", "--gate-config"):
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
    report = evaluate(project, std, today, gate_config=gc)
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
