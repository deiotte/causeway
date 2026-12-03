#!/usr/bin/env python3
"""trace.py — the digital thread in a project's SysML v2 text: which requirement
each model element satisfies, and which verification checks it.

    python3 tools/trace.py [project-dir] [--json]
    python3 tools/trace.py [project-dir] --id VR-1 [--json]

A requirement is identified by its SysML v2 short name, the ID in angle quotes:

    requirement def <'VR-1'> MaxCurbMass { ... }
    satisfy MaxCurbMass by demoVehicle;          // or: satisfy 'VR-1' by ...
    verification def MassTest { objective { verify MaxCurbMass; } }

That one ID is the thread. The same string a Survey row, an ADR's `forces`, a
change record and a test can cite is the one the model declares, so following it
needs no mapping table that can drift from the model. ADR 0075.

This reads the textual notation only, and only enough of it to follow those three
things: requirement declarations with a short name, `satisfy ... by ...`, and
`verify ...` inside a verification. It is not a SysML v2 parser and does not
check that a model is valid; an open-source parser does that. A model held in a
binary tool format is not read at all. Its exports can still be baselined (ADR
0073); its thread needs the tool or a text export.

Which files: the `.sysml` files `baselines/governed.json` governs when there is
one, else every `.sysml` file outside the usual vendored directories.

Exit codes: 0 every requirement is satisfied and verified · 3 one is not, or a
reference points at no requirement · 1 an error reading the project.
Advisory everywhere else: the gate's trace-closure check decides what blocks.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", "vendor", "third_party", ".venv", "venv", "dist", "build"}

# A name in SysML v2 text: a plain identifier or a quoted 'unrestricted name'.
NAME = r"(?:'[^'\n]+'|[A-Za-z_][A-Za-z0-9_]*)"
QNAME = rf"{NAME}(?:\s*::\s*{NAME})*"
REQ_DECL = re.compile(
    rf"\brequirement\b(?:\s+def\b)?\s*<\s*('[^'\n]+'|[A-Za-z_][\w.-]*)\s*>\s*({NAME})?")
SATISFY = re.compile(
    rf"\bsatisfy\b\s+(?:requirement\s+)?({QNAME})(?:\s*:\s*{QNAME})?\s+by\s+({QNAME})\s*;")
VERIFY = re.compile(rf"\bverify\b\s+(?:requirement\s+)?({QNAME})(?:\s*:\s*{QNAME})?\s*[;{{]")
VERIFICATION = re.compile(rf"\bverification\b(?:\s+def\b)?\s+(?:<[^>]*>\s*)?({NAME})")


def unquote(n: str) -> str:
    n = n.strip()
    return n[1:-1] if len(n) > 1 and n[0] == n[-1] == "'" else n


def last(qname: str) -> str:
    return unquote(re.split(r"\s*::\s*", qname.strip())[-1])


def strip_comments(text: str) -> str:
    """Blank out comments, keeping offsets so line numbers stay true.

    A `doc /* ... */` block and a plain `/* ... */` both go: nothing inside a
    comment is a declaration, and an example in a doc comment must not be read
    as a satisfy relationship. Quoted names are left alone.
    """
    out, i, n = [], 0, len(text)
    while i < n:
        c = text[i]
        if c == "'":
            j = text.find("'", i + 1)
            j = n - 1 if j < 0 else j
            out.append(text[i:j + 1]); i = j + 1
        elif text.startswith("//", i):
            j = text.find("\n", i)
            j = n if j < 0 else j
            out.append(" " * (j - i)); i = j
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2)
            j = n if j < 0 else j + 2
            out.append(re.sub(r"[^\n]", " ", text[i:j])); i = j
        else:
            out.append(c); i += 1
    return "".join(out)


def model_files(root: Path) -> list[Path]:
    gov = root / "baselines" / "governed.json"
    if gov.is_file():
        try:
            g = json.loads(gov.read_text(encoding="utf-8"))
            globs = [x for x in g.get("artifacts", []) if isinstance(x, str)]
        except (OSError, ValueError):
            globs = []
        if globs:
            here = Path(__file__).resolve().parent / "baseline.py"
            if here.is_file():
                import importlib.util
                sys.dont_write_bytecode = True
                spec = importlib.util.spec_from_file_location("causeway_baseline", here)
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                return [root / p for p in mod.governed_files(root, globs) if p.endswith(".sysml")]
    found = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            if name.endswith(".sysml"):
                found.append(Path(dirpath) / name)
    return found


def read_thread(root: Path) -> dict:
    """{"files", "requirements": {id: {...}}, "dangling": [...]}"""
    root = root.resolve()
    reqs: dict[str, dict] = {}
    by_name: dict[str, str] = {}
    satisfies, verifies = [], []
    files = model_files(root)
    for path in files:
        rel = path.relative_to(root).as_posix()
        raw = path.read_text(encoding="utf-8", errors="replace")
        text = strip_comments(raw)
        line_of = lambda pos: text.count("\n", 0, pos) + 1  # noqa: E731
        for m in REQ_DECL.finditer(text):
            rid = unquote(m.group(1))
            name = unquote(m.group(2)) if m.group(2) else ""
            doc = re.search(r"doc\s*/\*(.*?)\*/", raw[m.end():m.end() + 600], re.S)
            entry = reqs.setdefault(rid, {"id": rid, "name": name, "file": rel, "line": line_of(m.start()),
                                          "text": " ".join(doc.group(1).split()) if doc else "",
                                          "satisfied_by": [], "verified_by": [], "declared": []})
            entry["declared"].append(f"{rel}:{line_of(m.start())}")
            if name:
                by_name[name] = rid
        # Each verify belongs to the nearest verification declared before it.
        verifs = [(m.start(), unquote(m.group(1))) for m in VERIFICATION.finditer(text)]
        for m in SATISFY.finditer(text):
            satisfies.append((last(m.group(1)), last(m.group(2)), f"{rel}:{line_of(m.start())}"))
        for m in VERIFY.finditer(text):
            owner = next((v for pos, v in reversed(verifs) if pos < m.start()), None)
            verifies.append((last(m.group(1)), owner or "(no enclosing verification)",
                             f"{rel}:{line_of(m.start())}"))
    dangling = []

    def resolve(ref: str):
        return ref if ref in reqs else by_name.get(ref)

    for ref, element, where in satisfies:
        rid = resolve(ref)
        if rid:
            reqs[rid]["satisfied_by"].append({"element": element, "at": where})
        else:
            dangling.append({"kind": "satisfy", "ref": ref, "at": where})
    for ref, verification, where in verifies:
        rid = resolve(ref)
        if rid:
            reqs[rid]["verified_by"].append({"verification": verification, "at": where})
        else:
            dangling.append({"kind": "verify", "ref": ref, "at": where})
    for r in reqs.values():
        if len(r["declared"]) == 1:
            r.pop("declared")
    return {"files": [p.relative_to(root).as_posix() for p in files],
            "requirements": dict(sorted(reqs.items())), "dangling": dangling}


def open_ends(thread: dict) -> dict:
    reqs = thread["requirements"].values()
    return {"unsatisfied": [r["id"] for r in reqs if not r["satisfied_by"]],
            "unverified": [r["id"] for r in reqs if not r["verified_by"]],
            "duplicated": [r["id"] for r in reqs if r.get("declared")],
            "dangling": thread["dangling"]}


def main(argv: list[str]) -> int:
    root, as_json, only = Path("."), False, None
    it = iter(argv)
    for a in it:
        if a == "--json":
            as_json = True
        elif a == "--id":
            only = next(it, None)
            if not only:
                print("--id needs a requirement ID", file=sys.stderr)
                return 1
        elif a in ("-h", "--help"):
            print(__doc__.split("\n\n")[0])
            return 0
        elif a.startswith("-"):
            print(f"unknown option {a}", file=sys.stderr)
            return 1
        else:
            root = Path(a)
    if not root.is_dir():
        print(f"not a directory: {root}", file=sys.stderr)
        return 1
    try:
        thread = read_thread(root)
    except OSError as e:
        print(f"trace: {e}", file=sys.stderr)
        return 1
    ends = open_ends(thread)
    code = 3 if any(ends.values()) else 0
    if only:
        r = thread["requirements"].get(only)
        if as_json:
            print(json.dumps(r, indent=2))
            return 0 if r else 3
        if not r:
            print(f"{only}: no requirement with that short name in {len(thread['files'])} model file(s)")
            return 3
        thread = {**thread, "requirements": {only: r}}
    if as_json:
        print(json.dumps({**thread, "open": ends, "exit_code": code}, indent=2))
        return code
    print(f"Digital thread — {len(thread['files'])} model file(s), "
          f"{len(thread['requirements'])} requirement(s) with a short name")
    for r in thread["requirements"].values():
        print(f"\n  {r['id']}  {r['name']}  ({r['file']}:{r['line']})")
        if r["text"]:
            print(f"    {r['text']}")
        sat = ", ".join(s["element"] for s in r["satisfied_by"]) or "NOTHING — unsatisfied"
        ver = ", ".join(v["verification"] for v in r["verified_by"]) or "NOTHING — unverified"
        print(f"    satisfied by: {sat}")
        print(f"    verified by:  {ver}")
    if not only:
        for d in ends["dangling"]:
            print(f"\n  {d['kind']} at {d['at']} names {d['ref']}, which is no requirement here")
        for rid in ends["duplicated"]:
            print(f"\n  {rid} is declared more than once")
        print()
        print("  every requirement is satisfied and verified" if code == 0 else
              f"  open: {len(ends['unsatisfied'])} unsatisfied, {len(ends['unverified'])} unverified, "
              f"{len(ends['dangling'])} dangling")
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
