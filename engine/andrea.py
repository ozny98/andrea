# /// script
# requires-python = ">=3.10"
# dependencies = ["pypdf>=5,<7", "pypandoc_binary>=1.13,<2"]
# ///
"""andrea engine: the repeatable work behind the skills.

Run with `uv run engine/andrea.py`; uv provides Python and the libraries above.
Add `--with docling` after `uv run` for better reading of tables, formulas and scans.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import importlib.util
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import quote, unquote

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = 1
MATERIALS, KNOWLEDGE, DRAFTS, APPROVED, EXPORTS, GUIDE = (
    "1-Materials", "2-Knowledge", "3-Drafts", "4-Approved", "5-Exports", "Guide")
TEXT_TYPES = {".md", ".txt"}
DOCLING_ONLY = {".docx", ".pptx", ".html"}
SUPPORTED = TEXT_TYPES | DOCLING_ONLY | {".pdf"}
CHUNK = 1200
MAX_RESULTS, MAX_READ = 30, 20  # passages per command
MAX_CHARS, MIN_CHARS = 12000, 500  # JSON output budget: default and smallest allowed
TEACHER_MARK = "%%teacher-only%%"
ID_RE = re.compile(r"S-\d{4}-p\d{4}-[0-9a-f]{8}")
CITE_RE = re.compile(
    r"\[\[([^\]|#]+)(?:#page=(\d+))?\|[^\]]*\]\]\s*%%(S-\d{4}-p\d{4}-[0-9a-f]{8})%%")
# Wikilinks can't hold these characters, so such files get a standard link instead
UNLINKABLE = re.compile(r"[#|^\[\]%]")
CITE_LINK_RE = re.compile(
    r"\[[^\[\]]*\]\(([^)\s#]+)(?:#page=(\d+))?\)\s*%%(S-\d{4}-p\d{4}-[0-9a-f]{8})%%")


class Problem(Exception):
    """An expected problem, shown to the user as a plain sentence."""


# ---------- small helpers ----------

def has(module: str) -> bool:
    return importlib.util.find_spec(module) is not None


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_json(path: Path, default):
    return json.loads(path.read_text("utf-8")) if path.exists() else default


def write_text(path: Path, text: str) -> None:
    """Write through a temporary file so a crash never leaves half a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".tmp-")
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    os.replace(tmp, path)


def write_json(path: Path, data) -> None:
    write_text(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def make_folders(vault: Path) -> None:
    for folder in (MATERIALS, KNOWLEDGE, DRAFTS, APPROVED, EXPORTS, GUIDE):
        (vault / folder).mkdir(parents=True, exist_ok=True)


def open_vault(path: str) -> Path:
    vault = Path(path).expanduser().resolve()
    if not (vault / ".andrea/vault.json").exists():
        raise Problem(f"{vault} is not an andrea vault. Run project-init first.")
    return vault


def inside(vault: Path, name: str, folder: str = "") -> Path:
    """Resolve a file and refuse anything outside the vault (or a folder in it)."""
    raw = Path(name).expanduser()
    path = (raw if raw.is_absolute() else vault / raw).resolve()
    base = (vault / folder).resolve()
    if not path.is_relative_to(base):
        raise Problem(f"{name} is not inside {folder or 'the vault'}.")
    if not path.is_file():
        raise Problem(f"File not found: {name}")
    return path


# ---------- versions (Git) ----------

def git(vault: Path, *args: str, check: bool = True, env: dict | None = None) -> str:
    cmd = ["git", "-c", "user.name=andrea", "-c", "user.email=andrea@localhost",
           "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false",
           "-c", "core.autocrlf=false", "-c", "core.quotepath=false", *args]
    res = subprocess.run(cmd, cwd=vault, capture_output=True, text=True, encoding="utf-8",
                         env={**os.environ, **env} if env else None)
    if check and res.returncode:
        raise Problem(f"Git could not finish: {res.stderr.strip() or res.stdout.strip()}")
    return res.stdout.strip()


def save(vault: Path, message: str) -> bool:
    git(vault, "add", "-A")
    if not git(vault, "status", "--porcelain"):
        return False
    git(vault, "commit", "-m", message)
    return True


def milestones(vault: Path) -> list[str]:
    return [t for t in git(vault, "tag", "--list", "milestone-*").splitlines() if t]


def cmd_save(a):
    vault = open_vault(a.vault)
    print("Saved." if save(vault, a.message) else "Nothing new to save.")


def cmd_milestone(a):
    vault = open_vault(a.vault)
    errors, _ = check_vault(vault)
    if errors and not a.force:
        raise Problem("Not saved as a milestone, because the check found problems:\n- "
                      + "\n- ".join(errors))
    score = run_quality(vault)[0]
    previous = read_json(vault / ".andrea/last-quality.json", {}).get("score")
    if score is not None and previous is not None and score < previous and not a.force:
        raise Problem(f"Search quality fell from {previous}% to {score}% since the last "
                      "milestone. Review the changes, or go back with `restore`.")
    if score is not None:
        write_json(vault / ".andrea/last-quality.json", {"score": score})
    number = max([int(t.split("-")[1]) for t in milestones(vault)], default=0) + 1
    slug = re.sub(r"[^a-z0-9]+", "-", a.name.lower()).strip("-")[:40] or "saved"
    tag = f"milestone-{number:03d}-{slug}"
    quality = "not measured" if score is None else f"{score}%"
    save(vault, f"Milestone {number}: {a.name}")
    git(vault, "tag", "-a", tag, "-m", f"{a.name} | search quality: {quality}")
    print(f"Created {tag} (search quality: {quality}).")


def cmd_history(a):
    vault = open_vault(a.vault)
    print("MILESTONES")
    print(git(vault, "for-each-ref", "refs/tags/milestone-*", "--sort=-refname",
              "--format=%(refname:short)  %(creatordate:short)  %(contents:subject)") or "none")
    print("\nRECENT SAVES")
    print(git(vault, "log", f"-{a.limit}", "--date=format:%Y-%m-%d %H:%M",
              "--format=%h  %ad  %s"))


def preview_restore(vault: Path, commit: str) -> str:
    """List what a restore would change, unsaved edits included, without touching the vault.

    The wanted version is loaded into a temporary index and compared with the files on
    disk, so the vault's own index, history and files are only read.
    """
    with tempfile.TemporaryDirectory(prefix="andrea-preview-") as tmp:
        env = {"GIT_INDEX_FILE": str(Path(tmp) / "index")}
        git(vault, "read-tree", commit, env=env)
        changed = git(vault, "diff", "-R", "--no-renames", "--name-status", env=env)
        extra = git(vault, "ls-files", "--others", "--exclude-standard", env=env)
    return "\n".join(changed.splitlines() + [f"D\t{name}" for name in extra.splitlines()])


def cmd_restore(a):
    vault = open_vault(a.vault)
    if not re.fullmatch(r"[A-Za-z0-9][\w.-]*", a.version):
        raise Problem("Use a version name shown by `history`.")
    commit = git(vault, "rev-parse", "--verify", "--quiet", a.version + "^{commit}", check=False)
    if not commit:
        raise Problem(f"Version not found: {a.version}. Run `history` to see them.")
    if not git(vault, "ls-tree", "--name-only", commit, ".andrea/vault.json"):
        raise Problem("That version does not contain a complete vault.")
    changes = preview_restore(vault, commit)
    if not changes:
        print("The vault already matches that version.")
        return
    if not a.yes:
        print(f"Going back to {a.version} would change:\n{changes}\n\n"
              "Nothing has changed yet. Run again with --yes after the user agrees.")
        return
    save(vault, f"Automatic save before going back to {a.version}")
    undo = git(vault, "rev-parse", "--short", "HEAD")
    git(vault, "read-tree", "-u", "--reset", commit)
    if git(vault, "status", "--porcelain"):  # unsaved edits alone may have been the difference
        git(vault, "commit", "-m", f"Went back to {a.version}")
    make_folders(vault)  # Git removes folders that become empty
    print(f"Went back to {a.version}. To undo this, restore {undo}.")


# ---------- project-init ----------

START = """# {title}

Welcome. This folder holds your materials and everything made from them.

| Folder | What it is for | Who fills it |
| --- | --- | --- |
| `1-Materials` | Your books, handouts, past exams | **You** |
| `2-Knowledge` | Topic notes linked to your materials | Assistant; you can correct them |
| `3-Drafts` | New lessons and exams to review | Assistant; edit freely |
| `4-Approved` | Work you have approved | Moved here when you say "approve" |
| `5-Exports` | Word files ready to print or share | Assistant |
| `Guide` | How you teach and what you prefer | Both |

## Three steps
1. Put files in `1-Materials`. See [[Guide/What-to-add|What to add]].
2. Say: **"Prepare my materials."**
3. Say: **"Create a 45-minute lesson on ..."** or **"Create an exam on ..."**

## If something goes wrong
Say: **"Show me the saved versions"** or **"Go back to the last milestone."**
Your original files in `1-Materials` are not covered by versions, so keep your own copy.
"""

WHAT = """# What to add

Put files in `1-Materials`, with one subfolder per subject or course.

**Start with**
- the main textbook, or the chapters you use
- the syllabus or list of topics
- one lesson and one past exam you consider good examples

**Useful later:** exercises with solutions, marking schemes, slides.

**Good to know**
- PDFs with selectable text work best. Scans need extra checking.
- Use clear names, such as `Algebra - chapter 3.pdf`.
- Do not add pupils' names, marks, health details or other personal data.
- Only add materials that you are allowed to use with an AI service.
"""

PROFILE = """# Teaching profile

- Subject: {subject}
- Learners: {audience}
- Language of lessons and exams: {language}
- Usual lesson length: (to confirm)
- Usual exam length and marking scale: (to confirm)
- Accessibility needs of the class (no names): (to confirm)
"""

PREFS = """# Preferences

Rules the assistant follows every time. It adds a rule only after you agree.
"""

IGNORE = """# Original materials stay on this computer and are never changed by andrea
/1-Materials/
/5-Exports/
.DS_Store
Thumbs.db
.tmp-*
.obsidian/workspace*.json
.trash/
"""


def cmd_init(a):
    vault = Path(a.vault).expanduser().resolve()
    if (vault / ".andrea/vault.json").exists():
        print(f"Already prepared: {vault}. Nothing was changed.")
        return
    if vault.exists() and (not vault.is_dir() or any(vault.iterdir())):
        raise Problem(f"{vault} already contains files. Choose a new, empty folder.")
    if not shutil.which("git"):
        raise Problem("Git is missing. It is needed to undo mistakes. Install it, then try again.")
    make_folders(vault)
    fields = dict(title=a.title, subject=a.subject, audience=a.audience, language=a.language)
    write_text(vault / "START-HERE.md", START.format(**fields))
    write_text(vault / GUIDE / "What-to-add.md", WHAT)
    write_text(vault / GUIDE / "Teaching-profile.md", PROFILE.format(**fields))
    write_text(vault / GUIDE / "Preferences.md", PREFS)
    write_text(vault / KNOWLEDGE / "Map.md", "# Topic map\n\nNothing prepared yet.\n")
    write_text(vault / ".gitignore", IGNORE)
    write_text(vault / ".gitattributes", "* -text\n")
    write_json(vault / ".andrea/vault.json", {"schema": SCHEMA, **fields})
    write_json(vault / ".andrea/sources.json", {})
    git(vault, "init", "-q")
    save(vault, "New vault")
    git(vault, "tag", "-a", "milestone-001-new-vault", "-m", "New vault")
    print(f"Vault ready: {vault}\nAdd files to: {vault / MATERIALS}")


# ---------- vault-knowledge-bootstrap ----------

def chunks(text: str) -> list[str]:
    text = text.replace("\x00", "")
    out, buf = [], ""
    for line in text.splitlines():
        line = re.sub(r"[ \t]+", " ", line).strip()
        while len(line) > CHUNK:
            cut = line.rfind(" ", 0, CHUNK)
            cut = cut if cut > 0 else CHUNK
            if buf.strip():
                out.append(buf.strip())
                buf = ""
            out.append(line[:cut])
            line = line[cut:].strip()
        if len(buf) + len(line) > CHUNK:
            out.append(buf.strip())
            buf = ""
        buf += line + "\n"
    out.append(buf.strip())
    return [c for c in out if c]


def extract_docling(path: Path, formulas: bool, ocr: bool) -> dict[int, str]:
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.pipeline_options import PdfPipelineOptions
    from docling.document_converter import DocumentConverter, PdfFormatOption

    opts = PdfPipelineOptions()
    opts.do_formula_enrichment = formulas
    opts.do_ocr = ocr
    conv = DocumentConverter(
        format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=opts)})
    doc = conv.convert(path).document
    pages: dict[int, list[str]] = {n: [] for n in (doc.pages or {1: None})}
    for item, _ in doc.iterate_items():
        if hasattr(item, "export_to_markdown") and not getattr(item, "text", ""):
            text = item.export_to_markdown(doc)
        else:
            text = getattr(item, "text", "")
        if text:
            page = item.prov[0].page_no if getattr(item, "prov", None) else 1
            pages.setdefault(page, []).append(text)
    return {n: "\n".join(t) for n, t in pages.items()}


def extract_pypdf(path: Path) -> dict[int, str]:
    from pypdf import PdfReader

    reader = PdfReader(path)
    if reader.is_encrypted and not reader.decrypt(""):
        raise Problem("the PDF is protected by a password")
    return {n: page.extract_text() or "" for n, page in enumerate(reader.pages, 1)}


def extract(path: Path, choice: str, formulas: bool, ocr: bool) -> tuple[str, dict[int, str]]:
    kind = path.suffix.lower()
    if kind in TEXT_TYPES:
        return "text", {1: path.read_text("utf-8", errors="replace")}
    if choice in ("auto", "docling") and has("docling"):
        name = "docling" + ("+formulas" if formulas else "") + ("" if ocr else "-no-ocr")
        try:
            return name, extract_docling(path, formulas, ocr)
        except Exception as exc:
            if choice == "docling" or kind != ".pdf" or not has("pypdf"):
                raise
            reason = (str(exc).strip() or type(exc).__name__).splitlines()[0][:160]
            print(f"WARNING  Docling could not read this file, so basic mode was used: {reason}")
    if choice == "docling" or kind in DOCLING_ONLY:
        raise Problem("this file needs Docling (`uv run --with docling engine/andrea.py ingest ...`)")
    if not has("pypdf"):
        raise Problem("PDF support is missing; start andrea with `uv run`")
    return "basic", extract_pypdf(path)


def cmd_ingest(a):
    vault = open_vault(a.vault)
    base = vault / MATERIALS
    registry = read_json(vault / ".andrea/sources.json", {})
    files, skipped_links = [], []
    for p in sorted(base.rglob("*")):
        if p.name.startswith((".", "~$")) or not p.is_file():
            continue
        if not p.resolve().is_relative_to(base.resolve()):
            skipped_links.append(p)
        else:
            files.append(p)
    if not files:
        raise Problem(f"No files yet. Add some to {base}.")
    save(vault, "Automatic save before preparing materials")
    renamed: set[str] = set()
    counts = {"new": 0, "updated": 0, "unchanged": 0, "failed": 0}
    for p in skipped_links:
        print(f"SKIPPED  {p.name}: it is a shortcut to another folder")
    for path in files:
        rel = path.relative_to(vault).as_posix()
        if path.suffix.lower() not in SUPPORTED:
            print(f"SKIPPED  {rel}: file type not supported")
            continue
        sha = digest(path.read_bytes())
        sid = next((k for k, v in registry.items() if v["path"] == rel), None)
        if sid is None:
            twin = next((k for k, v in registry.items() if v["sha256"] == sha), None)
            if twin and (vault / registry[twin]["path"]).exists():
                print(f"SKIPPED  {rel}: same content as {registry[twin]['path']}")
                continue
            if twin:  # the file was renamed or moved
                old = registry[twin]["path"]
                registry[twin]["old_paths"] = sorted({*registry[twin].get("old_paths", []), old} - {rel})
                registry[twin]["path"] = rel
                renamed.add(twin)
                print(f"RENAMED  {old} is now {rel}")
                write_json(vault / ".andrea/sources.json", registry)
                sid = twin
        if sid and registry[sid]["sha256"] == sha and not a.redo:
            counts["unchanged"] += 1
            continue
        print(f"READING  {rel} ...", flush=True)
        try:
            method, pages = extract(path, a.extractor, a.formulas, not a.no_ocr)
        except Exception as exc:  # one bad file must not stop the others
            counts["failed"] += 1
            print(f"FAILED   {rel}: {exc}")
            continue
        counts["updated" if sid else "new"] += 1
        if sid is None:
            used = [*registry, *read_json(vault / ".andrea/removed.json", [])]
            sid = f"S-{max([int(k[2:]) for k in used], default=0) + 1:04d}"
        rows, seen, empty = [], set(), []
        for page, text in sorted(pages.items()):
            if len(re.sub(r"\W", "", text)) < 20:
                empty.append(page)
            for part in chunks(text):
                pid = f"{sid}-p{page:04d}-{digest(part.encode())[:8]}"
                if pid not in seen:
                    seen.add(pid)
                    rows.append({"id": pid, "page": page, "text": part})
        write_text(vault / f".andrea/passages/{sid}.jsonl",
                   "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
        registry[sid] = {**registry.get(sid, {}), "path": rel, "sha256": sha, "method": method, "pages": len(pages),
                         "passages": len(rows), "pages_without_text": empty}
        write_json(vault / ".andrea/sources.json", registry)
        print(f"READY    {sid}  {len(pages)} pages, {len(rows)} passages ({method})")
        if empty:
            print(f"WARNING  little or no text on pages: {', '.join(map(str, empty))}")
        if method == "basic":
            print("WARNING  read in basic mode: check formulas and tables against the original")
    for sid, info in registry.items():
        if not (vault / info["path"]).exists():
            print(f"MISSING  {sid} {info['path']}: original file is gone; extracted text was kept. "
                  "To stop using it, see `remove`")
    for name in relink(vault, renamed):
        print(f"UPDATED  {name}: links now use the new file name")
    save(vault, f"Prepared materials: {counts['new']} new, {counts['updated']} updated")
    print(", ".join(f"{v} {k}" for k, v in counts.items()))
    if counts["failed"]:
        raise Problem("Some files could not be read. The others are ready.")


# ---------- evidence ----------

def load_passages(vault: Path) -> dict[str, dict]:
    registry = read_json(vault / ".andrea/sources.json", {})
    out = {}
    for sid, info in registry.items():
        file = vault / f".andrea/passages/{sid}.jsonl"
        if file.exists():
            for line in file.read_text("utf-8").split("\n"):
                if line:
                    row = json.loads(line)
                    out[row["id"]] = {**row, "source": sid, "path": info["path"],
                                      "old_paths": info.get("old_paths", [])}
    return out


def cite(row: dict) -> str:
    anchor = f"#page={row['page']}" if row["path"].lower().endswith(".pdf") else ""
    name = " ".join(re.sub(r"[\[\]|%]", " ", Path(row["path"]).stem).split())
    label = f"{name}, p. {row['page']}" if anchor else name
    if UNLINKABLE.search(row["path"]):
        return f"[{label}]({quote(row['path'])}{anchor}) %%{row['id']}%%"
    return f"[[{row['path']}{anchor}|{label}]] %%{row['id']}%%"


def citations(text: str) -> list[tuple[str, str, str]]:
    """Every complete citation as (path, page, passage ID)."""
    return CITE_RE.findall(text) + [
        (unquote(path), page, pid) for path, page, pid in CITE_LINK_RE.findall(text)]


def relink(vault: Path, sources: set[str]) -> list[str]:
    """Point citations in notes and drafts to renamed files. Approved work is left as it is."""
    if not sources:
        return []
    rows, done = load_passages(vault), []

    def renew(match):
        path, page, pid = citations(match.group(0))[0]
        row = rows.get(pid)
        right = row and row["source"] in sources and path in row["old_paths"] and (
            not page or int(page) == row["page"])
        return cite(row) if right else match.group(0)

    for folder in (KNOWLEDGE, DRAFTS):
        for note in sorted((vault / folder).rglob("*.md")):
            old = note.read_bytes().decode("utf-8")
            new = CITE_LINK_RE.sub(renew, CITE_RE.sub(renew, old))
            if new != old:
                write_text(note, new)
                done.append(note.relative_to(vault).as_posix())
    return done


def cmd_remove(a):
    vault = open_vault(a.vault)
    registry = read_json(vault / ".andrea/sources.json", {})
    if a.source not in registry:
        raise Problem(f"Source not found: {a.source}. Run `sources` to see them.")
    path = registry[a.source]["path"]
    if (vault / path).exists():
        raise Problem(f"{path} is still in the vault. Ask the user to move or delete it first; "
                      "otherwise it would be prepared again.")
    users = [n.relative_to(vault).as_posix() for f in (KNOWLEDGE, DRAFTS, APPROVED)
             for n in sorted((vault / f).rglob("*.md"))
             if f"%%{a.source}-" in n.read_text("utf-8")]
    if users:
        print("These documents cite it and will need new sources:\n- " + "\n- ".join(users))
    if not a.yes:
        print(f"This would remove {path} from search. Nothing has changed yet. "
              "Run again with --yes after the user agrees.")
        return
    save(vault, f"Automatic save before removing {path}")
    del registry[a.source]
    write_json(vault / ".andrea/sources.json", registry)
    (vault / f".andrea/passages/{a.source}.jsonl").unlink(missing_ok=True)
    # Never give this ID to another source, or old citations could seem to match it
    removed = read_json(vault / ".andrea/removed.json", [])
    write_json(vault / ".andrea/removed.json", [*removed, a.source])
    tests = read_json(vault / ".andrea/quality.json", [])
    kept = [t for t in tests if t["source"] != a.source]
    if len(kept) != len(tests):
        write_json(vault / ".andrea/quality.json", kept)
        write_json(vault / ".andrea/last-quality.json", {"score": run_quality(vault)[0]})
        print(f"Removed {len(tests) - len(kept)} test question(s) about it.")
    save(vault, f"Removed {path}")
    print(f"Removed {path} from search. Earlier saved versions still contain its text.")


def find(vault: Path, query: str, limit: int, rows=None) -> tuple[list[dict], int]:
    """Return the best passages, best first, and how many matched in total."""
    rows = load_passages(vault) if rows is None else rows
    terms = []
    for word in re.findall(r"\w+", query.lower()):
        if len(word) > 2 or word.isdigit():
            terms.append(f'"{word}"')
            # Dropping the last letter also finds simple plurals, e.g. frazione/frazioni.
            # The exact word is searched too, so exact matches rank first.
            if len(word) > 4 and word.isalpha():
                terms.append(f'"{word[:-1]}"*')
    if not terms:
        raise Problem("Use at least one longer search word.")
    db = sqlite3.connect(":memory:")
    db.execute("CREATE VIRTUAL TABLE p USING fts5(id UNINDEXED, text, "
               "tokenize='unicode61 remove_diacritics 2')")
    db.executemany("INSERT INTO p VALUES (?, ?)", ((r["id"], r["text"]) for r in rows.values()))
    match = " OR ".join(terms)
    total = db.execute("SELECT count(*) FROM p WHERE p MATCH ?", (match,)).fetchone()[0]
    found = db.execute("SELECT id, snippet(p, 1, '', '', ' ... ', 28) FROM p WHERE p MATCH ? "
                       "ORDER BY bm25(p), id LIMIT ?", (match, limit)).fetchall()
    db.close()
    return [{**rows[i], "snippet": " ".join(s.split())} for i, s in found], total


def budget(a) -> int:
    if not a.json:
        if a.max_chars is not None:
            raise Problem("Use --max-chars together with --json.")
        return 0
    size = MAX_CHARS if a.max_chars is None else a.max_chars
    if size < MIN_CHARS:
        raise Problem(f"--max-chars must be at least {MIN_CHARS}.")
    return size


def fit(build, count: int, size: int) -> str:
    """Return JSON with as many whole items as fit in `size` characters, best first.

    `build(n)` describes the answer with its first n items. Items are never cut.
    """
    for n in range(count, -1, -1):
        text = json.dumps(build(n), ensure_ascii=False, separators=(",", ":"))
        if len(text) <= size:
            return text
    raise Problem("Even an empty answer is larger than --max-chars. Raise it, or ask for less.")


def reference(row: dict) -> dict:
    return {"passage_id": row["id"], "source_id": row["source"], "path": row["path"],
            "page": row["page"], "cite": cite(row)}


def cmd_search(a):
    size = budget(a)
    limit = max(1, min(a.limit, MAX_RESULTS))
    hits, total = find(open_vault(a.vault), a.query, limit)
    if a.json:
        def build(n):
            reasons = (["limit"] if total > len(hits) else []) + (
                ["max_chars"] if n < len(hits) else [])
            return {"schema": "andrea.search/1", "query": a.query, "limit": limit,
                    "max_chars": size, "matched": total, "returned": n, "omitted": total - n,
                    "truncated": n < total, "truncated_by": reasons,
                    "results": [{**reference(h), "text_chars": len(h["text"]),
                                 "snippet": h["snippet"]} for h in hits[:n]]}
        print(fit(build, len(hits), size))
        return
    if not hits:
        print("Nothing found. Try synonyms, or the language used in the materials.")
    for h in hits:
        print(f"{h['id']}\n  {h['snippet']}\n  cite: {cite(h)}")
    if a.limit > MAX_RESULTS and total > limit:
        print(f"NOTE  Showing {limit} of {total} matches, the most allowed at once.")


def cmd_read(a):
    size = budget(a)
    rows = load_passages(open_vault(a.vault))
    ids = list(dict.fromkeys(a.ids))
    if a.json:
        known = [i for i in ids if i in rows]
        missing = [i for i in ids if i not in rows]
        picked = known[:MAX_READ]

        def build(n):
            reasons = (["limit"] if len(known) > len(picked) else []) + (
                ["max_chars"] if n < len(picked) else [])
            return {"schema": "andrea.read/1", "max_chars": size, "returned": n,
                    "truncated": n < len(known), "truncated_by": reasons,
                    "omitted": known[n:], "missing": missing,
                    "passages": [{**reference(rows[i]), "text": rows[i]["text"]}
                                 for i in picked[:n]]}
        print(fit(build, len(picked), size))
        return 1 if missing else 0
    for pid in ids[:MAX_READ]:
        if pid not in rows:
            raise Problem(f"Passage not found: {pid}")
        print(f"--- {pid}\n{rows[pid]['text']}\ncite: {cite(rows[pid])}\n")
    if len(ids) > MAX_READ:
        print(f"NOTE  Showed the first {MAX_READ}. Not shown: {' '.join(ids[MAX_READ:])}")


def cmd_sources(a):
    for sid, i in read_json(open_vault(a.vault) / ".andrea/sources.json", {}).items():
        gaps = f"; no text on pages {i['pages_without_text']}" if i["pages_without_text"] else ""
        print(f"{sid}  {i['path']}  {i['pages']} pages, {i['passages']} passages, {i['method']}{gaps}")


# ---------- checks, approval, export ----------

def check_text(name: str, text: str, rows: dict) -> tuple[list[str], int]:
    errors = []
    cited = citations(text)
    for path, page, pid in cited:
        row = rows.get(pid)
        if not row:
            errors.append(f"{name}: cites a passage that no longer exists ({pid})")
        elif path not in (row["path"], *row["old_paths"]) or (page and int(page) != row["page"]):
            errors.append(f"{name}: link does not match its passage ({pid})")
    loose = set(ID_RE.findall(text)) - {c[2] for c in cited}
    errors += [f"{name}: incomplete citation ({pid})" for pid in sorted(loose)]
    return errors, len(cited)


def check_vault(vault: Path) -> tuple[list[str], list[str]]:
    rows = load_passages(vault)
    errors, warnings = [], []
    for folder in (KNOWLEDGE, DRAFTS, APPROVED):
        for path in sorted((vault / folder).rglob("*.md")):
            name = path.relative_to(vault).as_posix()
            found, count = check_text(name, path.read_text("utf-8"), rows)
            errors += found
            if any(p != rows[i]["path"] for p, _, i in citations(path.read_text("utf-8")) if i in rows):
                warnings.append(f"{name}: some links use a file's old name")
            if not count and path.name != "Map.md":
                warnings.append(f"{name}: has no citations")
    approved = read_json(vault / ".andrea/approved.json", {})
    for name, sha in approved.items():
        path = vault / name
        if not path.exists():
            errors.append(f"{name}: approved file is missing")
        elif digest(path.read_bytes()) != sha:
            errors.append(f"{name}: changed after approval")
    for path in (vault / APPROVED).rglob("*.md"):
        name = path.relative_to(vault).as_posix()
        if name not in approved:
            errors.append(f"{name}: is in {APPROVED} but was never approved")
    return errors, warnings


def cmd_check(a):
    errors, warnings = check_vault(open_vault(a.vault))
    for w in warnings:
        print("WARNING ", w)
    for e in errors:
        print("PROBLEM ", e)
    if errors:
        raise Problem(f"{len(errors)} problem(s) found.")
    print("Check passed. This confirms that citations exist, not that the content is correct.")


def cmd_approve(a):
    vault = open_vault(a.vault)
    path = inside(vault, a.file)
    in_approved = path.is_relative_to(vault / APPROVED)
    if not in_approved and not path.is_relative_to(vault / DRAFTS):
        raise Problem(f"Only files in {DRAFTS} or {APPROVED} can be approved.")
    name = path.relative_to(vault).as_posix()
    errors, count = check_text(name, path.read_text("utf-8"), load_passages(vault))
    if errors:
        raise Problem("Fix these before approving:\n- " + "\n- ".join(errors))
    if not count and not a.no_sources:
        raise Problem("It has no citations. If the user accepts that, add --no-sources.")
    target = path if in_approved else vault / APPROVED / path.relative_to(vault / DRAFTS)
    if target != path and target.exists() and not a.replace:
        raise Problem(f"{target.name} is already approved. If the user wants to replace it, "
                      "add --replace. The old version stays in history.")
    save(vault, f"Automatic save before approving {path.name}")
    if target != path:
        target.parent.mkdir(parents=True, exist_ok=True)
        os.replace(path, target)
    approved = read_json(vault / ".andrea/approved.json", {})
    approved[target.relative_to(vault).as_posix()] = digest(target.read_bytes())
    write_json(vault / ".andrea/approved.json", approved)
    save(vault, f"Approved {target.name}")
    print(f"Approved: {target.relative_to(vault).as_posix()}")


def cmd_export(a):
    vault = open_vault(a.vault)
    path = inside(vault, a.file)
    if not has("pypandoc"):
        raise Problem("Word export is missing; start andrea with `uv run`.")
    import pypandoc

    text = path.read_text("utf-8")
    if a.student:
        if TEACHER_MARK not in text:
            raise Problem(f"No {TEACHER_MARK} line, so answers cannot be separated safely.")
        text = text.split(TEACHER_MARK, 1)[0]
    text = re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S)
    text = CITE_LINK_RE.sub(lambda m: m.group(0)[1:].split("](", 1)[0], text)
    text = re.sub(r"%%.*?%%", "", text, flags=re.S)
    text = re.sub(r"!?\[\[[^\]|]+\|([^\]]+)\]\]", r"\1", text)
    text = re.sub(r"!?\[\[([^\]]+)\]\]", r"\1", text)
    out = vault / EXPORTS / f"{path.stem}{' - student' if a.student else ''}.docx"
    out.parent.mkdir(exist_ok=True)
    pypandoc.convert_text(text, "docx", format="markdown-yaml_metadata_block+lists_without_preceding_blankline",
                          outputfile=str(out), extra_args=["--sandbox"])
    print(f"Exported: {out}")


# ---------- quality: notice when a change made things worse ----------

def run_quality(vault: Path):
    tests = read_json(vault / ".andrea/quality.json", [])
    if not tests:
        return None, []
    rows = load_passages(vault)
    missed = [t for t in tests if not any(
        h["source"] == t["source"] and h["page"] == t["page"]
        for h in find(vault, t["question"], 5, rows)[0])]
    return round(100 * (len(tests) - len(missed)) / len(tests)), missed


def cmd_quality(a):
    vault = open_vault(a.vault)
    if a.add:
        question, pid = a.add
        row = load_passages(vault).get(pid)
        if not row:
            raise Problem(f"Passage not found: {pid}")
        tests = read_json(vault / ".andrea/quality.json", [])
        tests.append({"question": question, "source": row["source"], "page": row["page"]})
        write_json(vault / ".andrea/quality.json", tests)
        print(f"Added. {len(tests)} test question(s).")
        return
    score, missed = run_quality(vault)
    if score is None:
        print("No test questions yet.")
        return
    print(f"Search quality: {score}% (the right page is in the top 5)")
    for t in missed:
        print(f"MISSED  {t['question']} -> {t['source']} page {t['page']}")


# ---------- what to do next ----------

def vault_status(vault: Path) -> tuple[list[str], str]:
    """Facts about a vault, and the single most useful next step."""
    registry = read_json(vault / ".andrea/sources.json", {})
    by_path = {v["path"]: v["sha256"] for v in registry.values()}
    known = set(by_path.values())
    files = [p for p in (vault / MATERIALS).rglob("*")
             if p.is_file() and p.suffix.lower() in SUPPORTED and not p.name.startswith((".", "~$"))]
    waiting = [p for p in files if digest(p.read_bytes()) not in known]
    topics = [p for p in (vault / KNOWLEDGE).rglob("*.md") if p.name != "Map.md"]
    drafts = sorted((vault / DRAFTS).rglob("*.md"))
    approved = list((vault / APPROVED).rglob("*.md"))
    errors, _ = check_vault(vault)
    marks = milestones(vault)
    facts = [f"Materials: {len(files)} ({len(waiting)} not prepared yet)",
             f"Topic notes: {len(topics)}", f"Drafts to review: {len(drafts)}",
             f"Approved: {len(approved)}", f"Problems: {len(errors)}",
             f"Last milestone: {marks[-1] if marks else 'none'}"]
    if not files and not registry:
        step = f"Add files to {vault / MATERIALS}"
    elif errors:
        step = "Fix the problems shown by `check`"
    elif waiting:
        step = "Prepare the new materials (vault-knowledge-bootstrap)"
    elif not topics:
        step = "Finish the topic notes (vault-knowledge-bootstrap)"
    elif drafts:
        step = f"Review {drafts[0].name}, or ask for something new (content-build)"
    else:
        step = "Ask for a lesson or an exam (content-build)"
    return facts, step


def cmd_status(_):
    if not shutil.which("git"):
        print("Git is missing. It is needed to undo mistakes.\nNEXT: install Git")
        return
    vaults = sorted(p.parent.parent for p in (ROOT / "vaults").glob("*/.andrea/vault.json"))
    if not vaults:
        print("No vault yet.\nNEXT: set one up (project-init)")
    for vault in vaults:
        facts, step = vault_status(vault)
        print(f"VAULT {vault.relative_to(ROOT).as_posix()}")
        print("\n".join("  " + f for f in facts) + f"\n  NEXT: {step}")


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="andrea")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add(name, fn, help_, vault=True):
        p = sub.add_parser(name, help=help_)
        p.set_defaults(fn=fn)
        if vault:
            p.add_argument("vault")
        return p

    def json_options(p):
        p.add_argument("--json", action="store_true", help="answer for agents, limited in size")
        p.add_argument("--max-chars", type=int, help=f"with --json: size limit, {MAX_CHARS} if not set")

    add("status", cmd_status, "show every vault and its next step", vault=False)
    p = add("init", cmd_init, "create a vault")
    for field in ("title", "subject", "audience", "language"):
        p.add_argument(f"--{field}", required=True)
    p = add("ingest", cmd_ingest, "read new or changed materials")
    p.add_argument("--extractor", choices=["auto", "docling", "basic"], default="auto")
    p.add_argument("--formulas", action="store_true", help="Docling formula reading (slow)")
    p.add_argument("--no-ocr", action="store_true")
    p.add_argument("--redo", action="store_true", help="read unchanged files again")
    add("sources", cmd_sources, "list prepared materials")
    p = add("remove", cmd_remove, "stop using a deleted source")
    p.add_argument("source")
    p.add_argument("--yes", action="store_true")
    p = add("search", cmd_search, "find passages")
    p.add_argument("query")
    p.add_argument("--limit", type=int, default=8, help=f"at most {MAX_RESULTS}")
    json_options(p)
    p = add("read", cmd_read, "show full passages")
    p.add_argument("ids", nargs="+")
    json_options(p)
    add("check", cmd_check, "check citations and approved files")
    p = add("approve", cmd_approve, "approve a draft (only when the user says so)")
    p.add_argument("file")
    p.add_argument("--replace", action="store_true")
    p.add_argument("--no-sources", action="store_true")
    p = add("export", cmd_export, "make a Word file")
    p.add_argument("file")
    p.add_argument("--student", action="store_true", help="leave out the teacher-only part")
    p = add("quality", cmd_quality, "measure search quality")
    p.add_argument("--add", nargs=2, metavar=("QUESTION", "PASSAGE_ID"))
    add("save", cmd_save, "save a version").add_argument("message")
    p = add("milestone", cmd_milestone, "save a named, checked version")
    p.add_argument("name")
    p.add_argument("--force", action="store_true")
    add("history", cmd_history, "list versions").add_argument("--limit", type=int, default=10)
    p = add("restore", cmd_restore, "go back to a version")
    p.add_argument("version")
    p.add_argument("--yes", action="store_true")
    return ap


def main() -> int:
    if sys.version_info < (3, 10):
        print("PROBLEM: Python 3.10 or newer is needed.")
        return 1
    args = build_parser().parse_args()
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    try:
        return args.fn(args) or 0
    except Problem as exc:
        if getattr(args, "json", False):
            print(json.dumps({"schema": "andrea.error/1", "error": str(exc)}, ensure_ascii=False))
        else:
            print(f"PROBLEM: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
