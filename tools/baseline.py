#!/usr/bin/env python3
"""baseline.py — a project's published baselines: cut, sign, verify, check.

    python3 tools/baseline.py cut ID --approver-name N --approver-role R
                                     --principal P [--supersedes ID|none]
                                     [--change-record PATH ...] [--date YYYY-MM-DD]
                                     [FILE ...]
    python3 tools/baseline.py sign ID --key PRIVATE_KEY
    python3 tools/baseline.py verify FILE ... [--repo DIR] [--json]
    python3 tools/baseline.py check [--repo DIR] [--base REF] [--json]
    python3 tools/baseline.py reproduce [--repo DIR] [--json]

Answers the question a copy of a model cannot answer about itself: is this a
published version, and is it still the latest? A baseline is a manifest of
governed files by SHA-256, signed by its approver, and listed in an append-only
register. `verify` hashes whatever copy it is handed, from email, a share drive
or a tool export, and finds it in the register. It never reads the copy's name
or contents, so a binary model in a proprietary format verifies the same way a
SysML v2 text file does. ADR 0073.

Layout, all under the project root:

    baselines/governed.json     which files are governed, and where records live
    baselines/allowed-signers   SSH public keys trusted to sign a baseline
    baselines/<ID>.json         the manifest
    baselines/<ID>.json.sig     its detached SSH signature, namespace causeway-baseline
    baselines/PUBLISHED         the register: one line per published baseline

Offline, stdlib only, and SSH signing for the reason the standard's own releases
use it (ADR 0019): `ssh-keygen -Y verify` needs one file of keys and no network.

`reproduce` rebuilds every derived output `governed.json` declares — an export,
a report, a document generated from the model — with the command it names, and
compares the result with the committed bytes. A derived file nobody can rebuild
is a claim, not an output. It runs commands the repository declares, so run it
where you would run the repository's own build. ADR 0077.

Exit codes. verify: 0 every copy is CURRENT and its baseline's signature
verified · 5 the answer stands but no signature could be checked · 6 a copy is
SUPERSEDED · 7 a copy is NOT A VERSION OF RECORD · 8 the register or a signature
does not verify. Precedence 8 > 7 > 6 > 5 > 0. check: 0 · 5 · 8 the same way.
reproduce: 0 every derived output rebuilt byte for byte · 8 one differs or its
command failed. cut and sign: 0, or 1 with the reason. 2 is a usage error
everywhere.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

NAMESPACE = "causeway-baseline"
SCHEMA = "causeway-baseline/1"
GOVERNED_SCHEMA = "causeway-governed/1"
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
LINE_RE = re.compile(r"^(\S+) (\d{4}-\d{2}-\d{2}) sha256:([0-9a-f]{64}) supersedes (\S+)$")
DEFAULTS = {"allowed_signers": "baselines/allowed-signers", "change_records": "changes"}


class Usage(Exception):
    pass


def sha256_file(path: Path) -> tuple[str, int]:
    h = hashlib.sha256()
    n = 0
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
            n += len(chunk)
    return h.hexdigest(), n


def canonical(obj) -> bytes:
    """One byte form per manifest, so the digest in the register is reproducible."""
    return (json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def read_governed(root: Path) -> dict | None:
    p = root / "baselines" / "governed.json"
    if not p.is_file():
        return None
    g = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(g, dict) or not isinstance(g.get("artifacts"), list) or not g["artifacts"]:
        raise ValueError("baselines/governed.json needs a non-empty artifacts list of globs")
    return {**DEFAULTS, **g}


def glob_re(pattern: str) -> re.Pattern:
    """A repository glob: `**/` spans any number of directories, `*` and `?` stay in one."""
    out, i = "", 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif pattern.startswith("**", i):
            out, i = out + ".*", i + 2
        elif pattern[i] == "*":
            out, i = out + "[^/]*", i + 1
        elif pattern[i] == "?":
            out, i = out + "[^/]", i + 1
        else:
            out, i = out + re.escape(pattern[i]), i + 1
    return re.compile(out + r"\Z")


def is_governed(rel: str, globs: list[str]) -> bool:
    return not rel.startswith("baselines/") and any(glob_re(g).match(rel) for g in globs)


def governed_files(root: Path, globs: list[str]) -> list[str]:
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d != ".git"]
        for name in filenames:
            rel = (Path(dirpath) / name).relative_to(root).as_posix()
            if is_governed(rel, globs):
                out.append(rel)
    return sorted(out)


def read_register(root: Path) -> tuple[list[dict], list[str]]:
    """Entries in order, and the problems found reading them."""
    p = root / "baselines" / "PUBLISHED"
    entries, problems = [], []
    if not p.is_file():
        return entries, problems
    for n, raw in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        m = LINE_RE.match(line)
        if not m:
            problems.append(f"PUBLISHED line {n} is not `ID YYYY-MM-DD sha256:HEX supersedes ID|-`")
            continue
        entries.append({"id": m.group(1), "date": m.group(2), "digest": m.group(3),
                        "supersedes": None if m.group(4) == "-" else m.group(4), "line": n})
    return entries, problems


def ssh_verify(root: Path, signers: Path, manifest: Path, principal: str) -> tuple[bool | None, str]:
    """True verified, False failed, None could not check (the reason says which)."""
    if not shutil.which("ssh-keygen"):
        return None, "ssh-keygen not found"
    if not signers.is_file():
        return None, f"no {signers.relative_to(root).as_posix()}"
    sig = manifest.with_name(manifest.name + ".sig")
    if not sig.is_file():
        return False, f"no signature {sig.relative_to(root).as_posix()}"
    with manifest.open("rb") as data:
        r = subprocess.run(["ssh-keygen", "-Y", "verify", "-f", str(signers), "-I", principal,
                            "-n", NAMESPACE, "-s", str(sig)], stdin=data,
                           capture_output=True, text=True)
    if r.returncode == 0:
        return True, f"signed by {principal}"
    return False, f"signature does not verify for {principal}"


def load_baselines(root: Path) -> dict:
    """Read and check the register, every manifest it names, and their signatures.

    Returns {"entries", "manifests": {id: manifest}, "failures", "unchecked",
    "notes"}. A failure means the record does not tie; unchecked means a
    signature could not be looked at, which is not the same as a pass.
    """
    out = {"entries": [], "manifests": {}, "failures": [], "unchecked": [], "notes": [],
           "signatures": {}}
    try:
        gov = read_governed(root) or dict(DEFAULTS)
    except (OSError, ValueError, json.JSONDecodeError) as e:
        out["failures"].append(f"governed.json: {e}")
        gov = dict(DEFAULTS)
    signers = root / gov["allowed_signers"]
    entries, problems = read_register(root)
    out["entries"] = entries
    out["failures"].extend(problems)
    seen, prev = set(), None
    for e in entries:
        where = f"PUBLISHED line {e['line']} ({e['id']})"
        if not ID_RE.match(e["id"]):
            out["failures"].append(f"{where}: not a valid baseline ID")
            continue
        if e["id"] in seen:
            out["failures"].append(f"{where}: ID already published")
        seen.add(e["id"])
        want = prev["id"] if prev else None
        if e["supersedes"] != want:
            out["failures"].append(f"{where}: supersedes {e['supersedes'] or '-'}, "
                                   f"but the entry before it is {want or 'none'}")
        if prev and e["date"] < prev["date"]:
            out["failures"].append(f"{where}: dated before {prev['id']} ({prev['date']})")
        prev = e
        mpath = root / "baselines" / f"{e['id']}.json"
        if not mpath.is_file():
            out["failures"].append(f"{where}: no manifest baselines/{e['id']}.json")
            continue
        raw = mpath.read_bytes()
        if hashlib.sha256(raw).hexdigest() != e["digest"]:
            out["failures"].append(f"{where}: manifest digest differs from the register")
            continue
        try:
            m = json.loads(raw)
        except json.JSONDecodeError as ex:
            out["failures"].append(f"{where}: manifest is not JSON ({ex})")
            continue
        bad = manifest_problems(m, e)
        if bad:
            out["failures"].extend(f"{where}: {b}" for b in bad)
            continue
        for rec in m["change_records"]:
            if not (root / rec).is_file():
                out["failures"].append(f"{where}: change record {rec} is not in the repository")
        out["manifests"][e["id"]] = m
        ok, why = ssh_verify(root, signers, mpath, m["approver"]["principal"])
        out["signatures"][e["id"]] = {True: "verified", False: "failed", None: "unchecked"}[ok]
        if ok is False:
            out["failures"].append(f"{where}: {why}")
        elif ok is None:
            out["unchecked"].append(f"{e['id']}: {why}")
    listed = {e["id"] for e in entries}
    bdir = root / "baselines"
    if bdir.is_dir():
        for p in sorted(bdir.glob("*.json")):
            if p.name != "governed.json" and p.stem not in listed:
                out["notes"].append(f"baselines/{p.name} is not in PUBLISHED: a draft, not a version of record")
    return out


MADE_BY_KINDS = ("person", "tool", "ai")


def provenance_problems(made_by, entries: list[dict]) -> list[str]:
    """What a change record's `made_by` block fails to say. ADR 0077.

    Every record says what kind of hand made the edit. A tool names itself. An AI
    session names the agent, the model version, the task it was given and the
    published baseline it started from — enough that someone could run the same
    task from the same bytes and compare. `started_from` must be a published
    baseline, and the latest one: an edit that began from a superseded copy is
    the very failure a version of record exists to catch.
    """
    if not isinstance(made_by, dict) or str(made_by.get("kind") or "").strip() not in MADE_BY_KINDS:
        return ["made_by.kind is not one of person, tool, ai"]
    kind = str(made_by["kind"]).strip()
    need = {"person": [], "tool": ["agent"], "ai": ["agent", "model", "task", "started_from"]}[kind]
    out = [f"made_by.{k} is empty for a {kind} edit" for k in need
           if not str(made_by.get(k) or "").strip()]
    start = str(made_by.get("started_from") or "").strip().strip("\"'")
    if start:
        ids = [e["id"] for e in entries]
        if start.lower() == "none":
            if ids:
                out.append(f"made_by.started_from says none, but {ids[-1]} is published")
        elif start not in ids:
            out.append(f"made_by.started_from {start} is not a published baseline")
        elif start != ids[-1]:
            out.append(f"made_by.started_from {start} is superseded by {ids[-1]}: "
                       f"re-check the edit against {ids[-1]}")
    return out


def derived_outputs(gov: dict) -> list[dict]:
    """governed.json `derived`: [{"output", "command": [argv], "inputs": [...]}]."""
    out = []
    for i, d in enumerate(gov.get("derived") or []):
        if not isinstance(d, dict):
            raise ValueError(f"derived[{i}] is not an object")
        o, cmd = d.get("output"), d.get("command")
        if not isinstance(o, str) or not o or o.startswith("/") or ".." in Path(o).parts:
            raise ValueError(f"derived[{i}].output must be a path inside the repository")
        if not (isinstance(cmd, list) and cmd and all(isinstance(c, str) and c for c in cmd)):
            raise ValueError(f"derived[{i}].command must be a list of arguments, not a shell string")
        out.append({"output": o, "command": cmd,
                    "inputs": [x for x in d.get("inputs") or [] if isinstance(x, str)]})
    return out


def reproduce(root: Path, timeout: int = 600) -> list[dict]:
    """Rebuild each derived output and compare it with the committed bytes.

    The committed file is put back afterwards whatever happened, so a run never
    leaves the tree changed.
    """
    gov = read_governed(root)
    if gov is None:
        raise ValueError("no baselines/governed.json")
    results = []
    for d in derived_outputs(gov):
        path = root / d["output"]
        r = {"output": d["output"], "command": d["command"], "inputs": d["inputs"]}
        if not path.is_file():
            results.append({**r, "result": "missing", "detail": "no committed output to compare"})
            continue
        before = path.read_bytes()
        try:
            run = subprocess.run(d["command"], cwd=root, capture_output=True, text=True,
                                 timeout=timeout)
            if run.returncode != 0:
                tail = (run.stderr or run.stdout).strip().splitlines()[-1:] or [""]
                r.update(result="command-failed", detail=f"exit {run.returncode}: {tail[0]}")
            elif not path.is_file():
                r.update(result="command-failed", detail="the command did not write the output")
            else:
                after = path.read_bytes()
                same = after == before
                r.update(result="reproduced" if same else "differs",
                         committed=hashlib.sha256(before).hexdigest(),
                         rebuilt=hashlib.sha256(after).hexdigest())
        except (OSError, subprocess.TimeoutExpired) as e:
            r.update(result="command-failed", detail=str(e))
        finally:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(before)
        results.append(r)
    return results


def cmd_reproduce(root: Path, args: dict) -> int:
    results = reproduce(root)
    code = 8 if any(r["result"] != "reproduced" for r in results) else 0
    if args.get("json"):
        print(json.dumps({"derived": results, "exit_code": code}, indent=2))
        return code
    if not results:
        print("governed.json declares no derived outputs")
        return 0
    for r in results:
        print(f"  {r['result']:<15} {r['output']}" + (f"  ({r['detail']})" if r.get("detail") else ""))
    print("  every derived output rebuilds byte for byte" if code == 0 else
          "  a derived output does not rebuild from what is committed")
    return code


def manifest_problems(m, entry) -> list[str]:
    bad = []
    if not isinstance(m, dict) or m.get("schema") != SCHEMA:
        return [f"manifest schema is not {SCHEMA}"]
    if m.get("id") != entry["id"]:
        bad.append(f"manifest id {m.get('id')!r} differs from the register")
    if m.get("published") != entry["date"]:
        bad.append(f"manifest published {m.get('published')!r} differs from the register")
    if m.get("supersedes") != entry["supersedes"]:
        bad.append(f"manifest supersedes {m.get('supersedes')!r} differs from the register")
    a = m.get("approver")
    if not isinstance(a, dict) or not all(isinstance(a.get(k), str) and a.get(k).strip()
                                          for k in ("name", "role", "principal")):
        bad.append("approver needs a name, a role and a principal")
    if not isinstance(m.get("change_records"), list) or not m["change_records"]:
        bad.append("a baseline names at least one change record")
    files = m.get("files")
    if not isinstance(files, list) or not files or not all(
            isinstance(f, dict) and isinstance(f.get("path"), str)
            and re.fullmatch(r"[0-9a-f]{64}", str(f.get("sha256", ""))) for f in files):
        bad.append("files must list each path with its sha256")
    return bad


# ── commands ────────────────────────────────────────────────────────────────

def cmd_cut(root: Path, args: dict) -> int:
    bid = args["id"]
    if not ID_RE.match(bid):
        raise Usage(f"{bid!r} is not a valid baseline ID (letters, digits, . _ -)")
    gov = read_governed(root)
    if gov is None:
        print("no baselines/governed.json: copy templates/baselines-governed.json there first",
              file=sys.stderr)
        return 1
    for k in ("approver_name", "approver_role", "principal"):
        if not args.get(k):
            raise Usage(f"--{k.replace('_', '-')} is required")
    entries, problems = read_register(root)
    if problems:
        print("\n".join(problems), file=sys.stderr)
        return 1
    if any(e["id"] == bid for e in entries):
        print(f"{bid} is already published", file=sys.stderr)
        return 1
    latest = entries[-1]["id"] if entries else None
    sup = args.get("supersedes", "auto")
    sup = latest if sup == "auto" else (None if sup in ("none", "-") else sup)
    if sup != latest:
        print(f"a new baseline supersedes the latest one, {latest or 'none'}; got {sup or 'none'}",
              file=sys.stderr)
        return 1
    records = args.get("change_records") or []
    if not records:
        raise Usage("name at least one --change-record: a baseline says which changes it holds")
    for rec in records:
        if not (root / rec).is_file():
            print(f"change record {rec} does not exist", file=sys.stderr)
            return 1
    today = args.get("date") or date.today().isoformat()
    if entries and today < entries[-1]["date"]:
        print(f"{today} is before the latest baseline's date {entries[-1]['date']}", file=sys.stderr)
        return 1
    paths = args.get("files") or governed_files(root, gov["artifacts"])
    if not paths:
        print("no governed files match governed.json artifacts", file=sys.stderr)
        return 1
    files = []
    for rel in sorted(set(paths)):
        p = root / rel
        if not p.is_file():
            print(f"{rel} is not a file", file=sys.stderr)
            return 1
        digest, size = sha256_file(p)
        files.append({"path": rel, "sha256": digest, "bytes": size})
    manifest = {"schema": SCHEMA, "id": bid, "published": today, "supersedes": sup,
                "approver": {"name": args["approver_name"], "role": args["approver_role"],
                             "principal": args["principal"]},
                "change_records": sorted(set(records)), "files": files}
    raw = canonical(manifest)
    (root / "baselines" / f"{bid}.json").write_bytes(raw)
    reg = root / "baselines" / "PUBLISHED"
    head = "" if reg.is_file() else ("# Published baselines, oldest first. Append only: a line once\n"
                                     "# merged is never edited or removed. ADR 0073.\n")
    with reg.open("a", encoding="utf-8") as f:
        f.write(head + f"{bid} {today} sha256:{hashlib.sha256(raw).hexdigest()} supersedes {sup or '-'}\n")
    print(f"baselines/{bid}.json: {len(files)} file{'' if len(files) == 1 else 's'}, supersedes {sup or 'none'}")
    print(f"next: the approver signs it — python3 tools/baseline.py sign {bid} --key <their key>")
    return 0


def cmd_sign(root: Path, args: dict) -> int:
    bid, key = args["id"], args.get("key")
    if not key:
        raise Usage("--key is required")
    m = root / "baselines" / f"{bid}.json"
    if not m.is_file():
        print(f"no baselines/{bid}.json", file=sys.stderr)
        return 1
    if not shutil.which("ssh-keygen"):
        print("ssh-keygen not found — install openssh-client", file=sys.stderr)
        return 1
    sig = m.with_name(m.name + ".sig")
    if sig.exists():
        sig.unlink()
    r = subprocess.run(["ssh-keygen", "-Y", "sign", "-q", "-f", key, "-n", NAMESPACE, str(m)],
                       capture_output=True, text=True)
    if r.returncode != 0 or not sig.is_file():
        print(f"signing failed: {r.stderr.strip()}", file=sys.stderr)
        return 1
    print(f"baselines/{bid}.json.sig written")
    return 0


def cmd_check(root: Path, args: dict) -> int:
    b = load_baselines(root)
    if args.get("base"):
        appended = register_appended_only(root, args["base"])
        if appended is not None:
            b["failures"].extend(appended)
        else:
            b["notes"].append(f"could not read baselines/PUBLISHED at {args['base']}: "
                              "append-only not checked")
    code = 8 if b["failures"] else (5 if b["unchecked"] else 0)
    if args.get("json"):
        print(json.dumps({"published": [e["id"] for e in b["entries"]],
                          "latest": b["entries"][-1]["id"] if b["entries"] else None,
                          "signatures": b["signatures"], "failures": b["failures"],
                          "unchecked": b["unchecked"], "notes": b["notes"], "exit_code": code},
                         indent=2))
        return code
    n = len(b["entries"])
    print(f"{n} published baseline{'s' if n != 1 else ''}"
          + (f", latest {b['entries'][-1]['id']}" if n else ""))
    for f in b["failures"]:
        print(f"  FAIL  {f}")
    for u in b["unchecked"]:
        print(f"  ----  {u}: signature not checked")
    for note in b["notes"]:
        print(f"  note  {note}")
    if code == 0:
        print("  the register ties and every signature verifies")
    return code


def register_appended_only(root: Path, base: str) -> list[str] | None:
    r = subprocess.run(["git", "-C", str(root), "show", f"{base}:baselines/PUBLISHED"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        # No register at the base is an empty one, if the base itself resolves.
        ok = subprocess.run(["git", "-C", str(root), "rev-parse", "--verify", "--quiet",
                             f"{base}^{{commit}}"], capture_output=True).returncode == 0
        return [] if ok else None
    before = [ln for ln in r.stdout.splitlines() if ln.strip() and not ln.startswith("#")]
    now_path = root / "baselines" / "PUBLISHED"
    now = [ln for ln in (now_path.read_text(encoding="utf-8").splitlines() if now_path.is_file() else [])
           if ln.strip() and not ln.startswith("#")]
    if now[:len(before)] != before:
        return [f"PUBLISHED was edited, not appended to, since {base}: a published line changed or went away"]
    return []


def cmd_verify(root: Path, args: dict) -> int:
    copies = args.get("files") or []
    if not copies:
        raise Usage("name at least one file to verify")
    b = load_baselines(root)
    entries = [e for e in b["entries"] if e["id"] in b["manifests"]]
    latest = b["entries"][-1]["id"] if b["entries"] else None
    by_hash: dict[str, list[str]] = {}
    for e in entries:
        for f in b["manifests"][e["id"]]["files"]:
            by_hash.setdefault(f["sha256"], []).append(e["id"])
    order = [e["id"] for e in b["entries"]]
    results, worst = [], 0
    rank = {0: 0, 5: 1, 6: 2, 7: 3, 8: 4}
    for c in copies:
        p = Path(c)
        if not p.is_file():
            raise Usage(f"{c} is not a file")
        digest, _ = sha256_file(p)
        found = by_hash.get(digest, [])
        r = {"file": c, "sha256": digest, "matches": found, "latest_published": latest}
        if not found:
            r["status"], code = "NOT A VERSION OF RECORD", 7
        else:
            newest = max(found, key=order.index)
            r["baseline"] = newest
            sig = b["signatures"].get(newest)
            r["signature"] = sig
            if sig == "failed":
                r["status"], code = "UNVERIFIED", 8
            elif newest == latest:
                r["status"], code = "CURRENT", (5 if sig != "verified" else 0)
            else:
                r["status"], code = "SUPERSEDED", 6
                r["superseded_by"] = order[order.index(newest) + 1:]
        results.append(r)
        if rank[code] > rank[worst]:
            worst = code
    if b["failures"] and worst != 8:
        worst = 8
    if args.get("json"):
        print(json.dumps({"results": results, "failures": b["failures"],
                          "unchecked": b["unchecked"], "exit_code": worst}, indent=2))
        return worst
    for r in results:
        print(f"{r['file']}  sha256 {r['sha256'][:12]}…")
        if r["status"] == "NOT A VERSION OF RECORD":
            print("  matches no published baseline   -> NOT A VERSION OF RECORD")
            continue
        m = b["manifests"][r["baseline"]]
        print(f"  matches baseline {r['baseline']}, published {m['published']}, "
              f"approved by {m['approver']['name']} ({m['approver']['role']})")
        if r["status"] == "CURRENT":
            tail = "" if r["signature"] == "verified" else "  (signature not checked)"
            print(f"  latest published baseline: {latest}   -> CURRENT{tail}")
        elif r["status"] == "SUPERSEDED":
            print(f"  -> SUPERSEDED by {', '.join(r['superseded_by'])}")
        else:
            print("  its signature does not verify   -> UNVERIFIED")
    for f in b["failures"]:
        print(f"  FAIL  {f}")
    return worst


def parse(argv: list[str]) -> tuple[str, dict]:
    if not argv or argv[0] in ("-h", "--help"):
        raise Usage(__doc__.split("\n\n")[0])
    cmd, rest = argv[0], argv[1:]
    args: dict = {"files": [], "change_records": []}
    flags = {"--approver-name": "approver_name", "--approver-role": "approver_role",
             "--principal": "principal", "--supersedes": "supersedes", "--date": "date",
             "--key": "key", "--repo": "repo", "--base": "base"}
    i = 0
    positional = []
    while i < len(rest):
        a = rest[i]
        name, _, inline = a.partition("=")
        if name in flags or name == "--change-record":
            if inline:
                val = inline
            else:
                if i + 1 >= len(rest):
                    raise Usage(f"{name} needs a value")
                i += 1
                val = rest[i]
            if name == "--change-record":
                args["change_records"].append(val)
            else:
                args[flags[name]] = val
        elif a == "--json":
            args["json"] = True
        elif a.startswith("--"):
            raise Usage(f"unknown option {a}")
        else:
            positional.append(a)
        i += 1
    if cmd in ("cut", "sign"):
        if not positional:
            raise Usage(f"{cmd} needs a baseline ID")
        args["id"], args["files"] = positional[0], positional[1:]
    elif cmd in ("verify", "check"):
        args["files"] = positional
    elif cmd == "reproduce":
        if positional:
            raise Usage("reproduce takes no files: governed.json names the derived outputs")
    else:
        raise Usage(f"unknown command {cmd}: cut, sign, verify, check or reproduce")
    return cmd, args


def main(argv: list[str]) -> int:
    try:
        cmd, args = parse(argv)
        root = Path(args.get("repo") or os.getcwd()).resolve()
        if cmd in ("verify",):
            # Copies are named relative to where the person stands, not the repo.
            args["files"] = [str(Path(f).resolve()) if not Path(f).is_absolute() else f
                             for f in args["files"]]
        return {"cut": cmd_cut, "sign": cmd_sign, "verify": cmd_verify, "check": cmd_check,
                "reproduce": cmd_reproduce}[cmd](root, args)
    except Usage as e:
        print(e, file=sys.stderr)
        return 2
    except (OSError, ValueError, json.JSONDecodeError) as e:
        print(f"baseline: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
