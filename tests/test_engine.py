import filecmp
import base64
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENGINE = ROOT / "engine/andrea.py"


def make_pdf(pages):
    """A minimal valid PDF, so that no private or licensed file is needed."""
    n = len(pages)
    objs = ["<< /Type /Catalog /Pages 2 0 R >>",
            f"<< /Type /Pages /Count {n} /Kids [{' '.join(f'{4 + 2 * i} 0 R' for i in range(n))}] >>",
            "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    for i, text in enumerate(pages):
        stream = f"BT /F1 12 Tf 50 700 Td ({text}) Tj ET"
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents {5 + 2 * i} 0 R "
                    "/Resources << /Font << /F1 3 0 R >> >> >>")
        objs.append(f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream")
    out, offsets = "%PDF-1.4\n", []
    for i, obj in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{obj}\nendobj\n"
    start = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n"
    out += "".join(f"{o:010d} 00000 n \n" for o in offsets)
    out += f"trailer << /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n"
    return out.encode()


def make_book(pages, outline=(), labels_from=None):
    """A PDF with a built-in table of contents and printed page numbers."""
    import io
    from pypdf import PdfWriter
    w = PdfWriter(clone_from=io.BytesIO(make_pdf(pages)))
    if labels_from:
        w.set_page_label(0, labels_from - 2, "/r")
        w.set_page_label(labels_from - 1, len(pages) - 1, "/D", start=1)
    parents = {}
    for page, level, title in outline:
        parents[level] = w.add_outline_item(title=title, page_number=page - 1,
                                            parent=parents.get(level - 1) if level else None)
    out = io.BytesIO()
    w.write(out)
    return out.getvalue()


class VaultCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.v = Path(self.tmp.name) / "Scuola è bella"
        self.run_ok("init", "--title", "Matematica", "--subject", "Math",
                    "--audience", "12", "--language", "Italian")

    def tearDown(self):
        self.tmp.cleanup()

    def run_cmd(self, cmd, *args):
        r = subprocess.run([sys.executable, str(ENGINE), cmd, str(self.v), *args],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertNotIn("Traceback", r.stderr)
        return r.returncode, r.stdout

    def run_ok(self, cmd, *args):
        code, out = self.run_cmd(cmd, *args)
        self.assertEqual(code, 0, out)
        return out

    def run_bad(self, cmd, *args):
        code, out = self.run_cmd(cmd, *args)
        self.assertEqual(code, 1, out)
        return out

    def add(self, name="frazioni.md", text="Le frazioni equivalenti hanno lo stesso valore."):
        path = self.v / "1-Materials" / name
        path.write_bytes(text if isinstance(text, bytes) else text.encode())
        return self.run_ok("ingest")

    def cite(self, query="frazione"):
        return re.search(r"cite: (.+)", self.run_ok("search", query)).group(1)

    def draft(self, text, name="Lezione.md"):
        (self.v / "3-Drafts" / name).write_text(text, encoding="utf-8")
        return f"3-Drafts/{name}"


class EngineTest(VaultCase):
    def test_import_teaching_notes_preserves_user_edits(self):
        source = self.v.parent / "teacher.md"
        source.write_text("# My approach\n\nUse picture matching.\n", encoding="utf-8")
        self.run_ok("profile-import", str(source))
        notes = self.v / "Guide/Teaching-notes.md"
        self.assertEqual(notes.read_text("utf-8"), source.read_text("utf-8"))
        notes.write_text("My edited notes", encoding="utf-8")
        self.assertIn("already exist", self.run_bad("profile-import", str(source)))
        self.assertEqual(notes.read_text("utf-8"), "My edited notes")
        self.run_bad("profile-import", str(self.v.parent / "missing.md"))

    def test_import_image_does_not_overwrite_or_accept_non_images(self):
        source = self.v.parent / "a picture.png"
        data = base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRZkAAAAASUVORK5CYII=")
        source.write_bytes(data)
        self.assertIn("3-Drafts/images/a-picture.png", self.run_ok("image-import", str(source)))
        target = self.v / "3-Drafts/images/a-picture.png"
        self.assertEqual(target.read_bytes(), data)
        self.assertIn("already exists", self.run_bad("image-import", str(source)))
        self.assertEqual(target.read_bytes(), data)
        source.write_bytes(b"not an image")
        self.assertIn("PNG or JPEG", self.run_bad("image-import", str(source)))
        self.run_bad("image-import", str(self.v.parent / "missing.png"))

    def test_vault_receives_worksheet_workflow(self):
        for folder in (".agents", ".claude"):
            skill = self.v / folder / "skills/content-build/SKILL.md"
            reference = skill.parent / "references/worksheet-design.md"
            self.assertTrue(reference.is_file())
            content = skill.read_text("utf-8")
            self.assertIn("Guide/Teaching-notes.md", content)
            self.assertIn("uv run .andrea/andrea.py export", content)
            self.assertNotIn("--with weasyprint engine/andrea.py", content)

    def test_init_is_safe(self):
        (self.v / "START-HERE.md").write_text("mine")
        self.run_ok("init", "--title", "x", "--subject", "x", "--audience", "x", "--language", "x")
        self.assertEqual((self.v / "START-HERE.md").read_text(), "mine")
        other = self.v.parent / "full"
        other.mkdir()
        (other / "a.txt").write_text("a")
        self.v = other
        self.run_bad("init", "--title", "x", "--subject", "x", "--audience", "x", "--language", "x")
        self.assertEqual([p.name for p in other.iterdir()], ["a.txt"])

    def test_pdf_pages_and_unreadable_page(self):
        out = self.add("book.pdf", make_pdf(["Equivalent fractions have the same value", "",
                                             "Probability of independent events is a product"]))
        self.assertIn("little or no text on pages: 2", out)
        self.assertIn("book.pdf#page=3|book, p. 3", self.cite("probability"))

    def test_unchanged_renamed_duplicate_and_broken(self):
        self.add()
        self.assertIn("1 unchanged", self.run_ok("ingest"))
        m = self.v / "1-Materials"
        (m / "frazioni.md").rename(m / "nuovo.md")
        self.assertIn("1 unchanged", self.run_ok("ingest"))
        self.assertIn("nuovo.md", self.cite())
        (m / "copy.md").write_bytes((m / "nuovo.md").read_bytes())
        self.assertIn("same content", self.run_ok("ingest"))
        (m / "bad.pdf").write_bytes(b"not a pdf")
        (m / "z.md").write_text("Geometria dei triangoli rettangoli")
        out = self.run_bad("ingest")
        self.assertIn("FAILED", out)
        self.assertIn("1 new", out)

    def test_changed_source_breaks_citation_visibly(self):
        self.add()
        self.draft("Testo " + self.cite())
        self.run_ok("check")
        self.add(text="Le frazioni proprie sono minori di uno.")
        self.assertIn("no longer exists", self.run_bad("check"))

    def test_forged_page_is_caught(self):
        self.add("book.pdf", make_pdf(["Equivalent fractions have the same value"]))
        self.draft(self.cite("fractions").replace("#page=1|", "#page=9|"))
        self.assertIn("does not match", self.run_bad("check"))

    def test_exact_match_ranks_first(self):
        self.add("book.pdf", make_pdf([f"Page about exercise{i} and algebra" for i in (7, 77, 777, 770)]))
        self.assertIn("page=3", self.cite("exercise777"))

    def test_approval(self):
        self.add()
        self.assertIn("no citations", self.run_bad("approve", self.draft("niente")))
        self.run_bad("approve", "START-HERE.md")
        self.run_bad("approve", "../x.md")
        self.run_ok("approve", self.draft("A " + self.cite()))
        self.run_ok("check")
        approved_before = (self.v / "4-Approved/Lezione.md").read_bytes()
        self.run_bad("approve", self.draft("B " + self.cite()))
        self.assertEqual((self.v / "4-Approved/Lezione.md").read_bytes(), approved_before)
        self.run_ok("approve", "3-Drafts/Lezione.md", "--replace")
        (self.v / "4-Approved/Lezione.md").write_text("changed")
        self.assertIn("changed after approval", self.run_bad("check"))
        self.assertIn("changed after approval", self.run_bad("milestone", "x"))

    def test_restore_previews_then_goes_back_and_can_be_undone(self):
        self.add()
        self.run_ok("milestone", "Buona versione")
        pref = self.v / "Guide/Preferences.md"
        good = pref.read_text()
        pref.write_text("bad rule")
        self.draft("later " + self.cite())
        self.assertIn("Nothing has changed yet", self.run_ok("restore", "milestone-002-buona-versione"))
        self.assertEqual(pref.read_text(), "bad rule")
        out = self.run_ok("restore", "milestone-002-buona-versione", "--yes")
        self.assertEqual(pref.read_text(), good)
        self.assertFalse((self.v / "3-Drafts/Lezione.md").exists())
        self.assertTrue((self.v / "1-Materials/frazioni.md").exists())
        self.run_ok("restore", re.search(r"restore (\w+)\.", out).group(1), "--yes")
        self.assertEqual(pref.read_text(), "bad rule")
        self.assertTrue((self.v / "3-Drafts/Lezione.md").exists())
        self.run_bad("restore", "--yes", "nope")

    def test_preview_preserves_git_and_files(self):
        self.add()
        self.run_ok("milestone", "before")
        (self.v / "Guide/Preferences.md").write_text("staged")
        subprocess.run(["git", "add", "Guide/Preferences.md"], cwd=self.v, check=True)
        (self.v / "Guide/Preferences.md").write_text("unstaged")
        (self.v / "3-Drafts/new.md").write_text("untracked")
        def snapshot():
            return {p.relative_to(self.v).as_posix(): p.read_bytes()
                    for p in self.v.rglob("*") if p.is_file()}
        before = snapshot()
        out = self.run_ok("restore", "milestone-002-before")
        self.assertIn("Guide/Preferences.md", out)
        self.assertIn("3-Drafts/new.md", out)
        self.assertEqual(before, snapshot())

    def test_json_retrieval_and_budget(self):
        self.add("book.pdf", make_pdf(["Equivalent fractions have the same value",
                                       "Fractions describe portions of a whole"]))
        result = json.loads(self.run_ok("search", "fractions", "--json", "--limit", "1"))
        self.assertTrue(result["truncated"])
        hit = result["passages"][0]
        self.assertEqual(hit["citation"], self.cite("fractions"))
        self.assertIn("#page=", hit["citation"])
        self.assertNotIn("text", hit)
        read = json.loads(self.run_ok("read", hit["id"], "--json"))
        self.assertEqual(read["passages"][0]["citation"], hit["citation"])
        self.assertIn("fractions", read["passages"][0]["text"].lower())
        bounded = self.run_ok("search", "fractions", "--json", "--max-bytes", "100")
        self.assertLessEqual(len(bounded.encode("utf-8")), 100)
        self.assertTrue(json.loads(bounded)["truncated"])
        bounded = self.run_ok("read", hit["id"], "--json", "--max-bytes", "100")
        self.assertLessEqual(len(bounded.encode("utf-8")), 100)
        self.assertTrue(json.loads(bounded)["truncated"])
        self.assertIn("too small", self.run_bad("read", hit["id"], "--json", "--max-bytes", "1"))
        self.assertIn("Passage not found", self.run_bad("read", hit["id"], "missing", "--json"))

    def files(self):
        return {p.relative_to(self.v).as_posix(): p.read_bytes() for p in self.v.rglob("*") if p.is_file()}

    def test_special_characters_in_file_names(self):
        names = ["C# intro.pdf", "100% [new] (v2) ^ caffè.pdf"]
        for i, name in enumerate(names):
            self.add(name, make_pdf([f"Equivalent fractions topic{i} have the same value"]))
        for i, name in enumerate(names):
            cite = self.cite(f"topic{i}")
            self.run_ok("approve", self.draft(f"Claim {cite}", f"L{i}.md"))
            self.draft(cite.replace("#page=1", "#page=7"), "bad.md")
            self.assertIn("does not match", self.run_bad("check"))
            (self.v / "3-Drafts/bad.md").unlink()
        self.run_ok("check")
        try:
            import pypandoc
        except ImportError:
            return
        self.run_ok("export", "4-Approved/L0.md")
        text = pypandoc.convert_file(str(self.v / "5-Exports/L0.docx"), "plain").replace("\u00a0", " ")
        self.assertEqual(text.strip(), "Claim C# intro, p. 1")

    def test_renamed_file_keeps_citations(self):
        self.add("old.pdf", make_pdf(["Equivalent fractions have the same value"]))
        self.draft("Claim " + self.cite("fractions"))
        self.run_ok("approve", self.draft("Approved " + self.cite("fractions"), "ok.md"))
        approved = (self.v / "4-Approved/ok.md").read_bytes()
        m = self.v / "1-Materials"
        (m / "old.pdf").rename(m / "C# new.pdf")
        self.assertIn("UPDATED  3-Drafts/Lezione.md", self.run_ok("ingest"))
        self.assertIn("4-Approved/ok.md: some links use a file's old name", self.run_ok("check"))
        self.assertEqual((self.v / "4-Approved/ok.md").read_bytes(), approved)
        self.assertEqual((self.v / "3-Drafts/Lezione.md").read_text("utf-8"),
                         "Claim " + self.cite("fractions"))

    def test_remove_source(self):
        self.add("a.md", "Le frazioni equivalenti hanno lo stesso valore.")
        self.add("b.md", "Geometria dei triangoli rettangoli")
        pid = re.search(r"%%(.+)%%", self.cite("geometria")).group(1)
        self.run_ok("quality", "--add", "triangoli rettangoli", pid)
        self.draft("Claim " + self.cite("geometria"))
        self.run_bad("remove", "S-0002")  # the original is still there
        self.run_bad("remove", "../x")
        (self.v / "1-Materials/b.md").unlink()
        self.run_ok("ingest")
        before = self.files()
        self.assertIn("3-Drafts/Lezione.md", self.run_ok("remove", "S-0002"))
        self.assertEqual(self.files(), before)
        self.run_ok("remove", "S-0002", "--yes")
        self.assertIn("Nothing found", self.run_ok("search", "geometria"))
        self.assertIn("no longer exists", self.run_bad("check"))
        self.assertIn("No test questions", self.run_ok("quality"))
        self.assertIn("S-0003", self.add("c.md", "Probabilità degli eventi indipendenti"))
        (self.v / "3-Drafts/Lezione.md").unlink()
        self.run_ok("milestone", "clean")

    def test_read_says_what_it_left_out(self):
        for i in range(22):
            (self.v / f"1-Materials/f{i:02d}.md").write_text(f"Le frazioni, esempio {i}.")
        self.run_ok("ingest")
        ids = [r["id"] for r in __import__("andrea").load_passages(self.v.resolve()).values()] \
            if False else re.findall(r"S-\d{4}-p\d{4}-[0-9a-f]{8}", "".join(
                p.read_text() for p in (self.v / ".andrea/passages").glob("*.jsonl")))
        self.assertIn("Not shown: " + " ".join(ids[20:]), self.run_ok("read", *ids))

    def test_milestone_refused_when_quality_falls(self):
        self.add()
        pid = re.search(r"%%(.+)%%", self.cite()).group(1)
        self.run_ok("quality", "--add", "frazioni equivalenti", pid)
        self.assertIn("100%", self.run_ok("milestone", "good"))
        self.add(text="Tutto un altro argomento, senza parole utili.")
        self.assertIn("fell from 100% to 0%", self.run_bad("milestone", "worse"))

    def test_student_export_has_no_answers(self):
        try:
            import pypandoc
        except ImportError:
            self.skipTest("pypandoc_binary is missing")
        self.run_bad("export", self.draft("No marker"), "--student")
        legacy = self.draft("# Esercizi\n\nDomanda\n\n## Soluzioni\n\nRisposta")
        self.assertIn("cannot be separated safely", self.run_bad("export", legacy, "--student"))
        self.assertFalse((self.v / "5-Exports/Lezione - student.docx").exists())
        f = self.draft("# Verifica\n\nCalcola $\\frac{1}{2}$\n\n%%teacher-only%%\n\nSOLUZIONE [[a.pdf#page=2|A, p. 2]] %%x%%")
        self.run_ok("export", f, "--student")
        self.run_ok("export", f)
        read = lambda n: pypandoc.convert_file(str(self.v / "5-Exports" / n), "plain").replace("\u00a0", " ")
        self.assertNotIn("SOLUZIONE", read("Lezione - student.docx"))
        self.assertIn("SOLUZIONE A, p. 2", read("Lezione.docx"))

    def test_pdf_student_export_with_image_and_missing_assets(self):
        try:
            import weasyprint  # noqa: F401
            from pypdf import PdfReader
        except ImportError:
            self.skipTest("optional PDF export dependencies are missing")
        source = self.v.parent / "shape.png"
        source.write_bytes(base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRZkAAAAASUVORK5CYII="))
        self.run_ok("image-import", str(source))
        image = self.v / "3-Drafts/images/shape.png"
        name = self.draft("# Attività\n\n![Forma](images/shape.png)\n\nScrivi una parola.\n\n%%teacher-only%%\n\nSOLUZIONE SEGRETA")
        self.run_ok("export", name, "--format", "pdf", "--student")
        pdf = PdfReader(self.v / "5-Exports/Lezione - student.pdf")
        self.assertIn("Scrivi una parola", " ".join(p.extract_text() for p in pdf.pages))
        self.assertNotIn("SOLUZIONE SEGRETA", " ".join(p.extract_text() for p in pdf.pages))
        self.assertTrue(any("/XObject" in p["/Resources"] for p in pdf.pages))
        before = (self.v / "5-Exports/Lezione - student.pdf").read_bytes()
        self.draft("![missing](missing.png)\n\n%%teacher-only%%\n")
        self.assertIn("could not be loaded", self.run_bad("export", name, "--format", "pdf", "--student"))
        self.assertEqual(before, (self.v / "5-Exports/Lezione - student.pdf").read_bytes())
        self.draft("![remote](https://example.com/image.png)\n\n%%teacher-only%%\n")
        self.assertIn("only local vault", self.run_bad("export", name, "--format", "pdf", "--student"))
        image.write_bytes(b"not an image")
        self.draft("![bad](images/shape.png)\n\n%%teacher-only%%\n")
        self.assertIn("could not be loaded", self.run_bad("export", name, "--format", "pdf", "--student"))
        self.run_bad("export", self.draft("No marker"), "--format", "pdf", "--student")

    def test_pdf_obsidian_images_and_ambiguous_embeds(self):
        try:
            import weasyprint  # noqa: F401
            from pypdf import PdfReader
        except ImportError:
            self.skipTest("optional PDF export dependencies are missing")
        data = base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRZkAAAAASUVORK5CYII=")
        images = self.v / "3-Drafts/images"
        images.mkdir()
        (images / "forma.png").write_bytes(data)
        name = self.draft("# Attività\n\n![[images/forma.png|300]]\n\n%%teacher-only%%\n\nSEGRETO")
        self.run_ok("export", name, "--format", "pdf", "--student")
        pdf_path = self.v / "5-Exports/Lezione - student.pdf"
        pdf = PdfReader(pdf_path)
        self.assertTrue(any("/XObject" in p["/Resources"] for p in pdf.pages))
        self.assertNotIn("SEGRETO", " ".join(p.extract_text() for p in pdf.pages))
        self.draft("![[forma.png]]\n\n%%teacher-only%%\n")
        self.run_ok("export", name, "--format", "pdf", "--student")
        before = pdf_path.read_bytes()
        self.draft("![[mancante.png|300]]\n\n%%teacher-only%%\n")
        self.assertIn("not found", self.run_bad("export", name, "--format", "pdf", "--student"))
        self.assertEqual(pdf_path.read_bytes(), before)
        (self.v / "Guide/forma.png").write_bytes(data)
        self.draft("![[forma.png]]\n\n%%teacher-only%%\n")
        self.assertIn("More than one image", self.run_bad("export", name, "--format", "pdf", "--student"))
        self.draft("![[3-Drafts/images/forma.png]]\n\n%%teacher-only%%\n")
        self.run_ok("export", name, "--format", "pdf", "--student")
        before = pdf_path.read_bytes()
        outside = self.v.parent / "outside.png"
        outside.write_bytes(data)
        self.draft("![[../../outside.png]]\n\n%%teacher-only%%\n")
        self.assertIn("outside the vault", self.run_bad("export", name, "--format", "pdf", "--student"))
        self.draft("![[fonte.pdf]]\n\n%%teacher-only%%\n")
        self.assertIn("cannot include", self.run_bad("export", name, "--format", "pdf", "--student"))
        self.assertEqual(pdf_path.read_bytes(), before)

    def test_materials_are_not_versioned(self):
        self.add()
        tracked = subprocess.run(["git", "ls-files"], cwd=self.v, capture_output=True, text=True).stdout
        self.assertNotIn("1-Materials", tracked)
        self.assertIn(".andrea/passages/S-0001.jsonl", tracked)


class VaultFolderTest(VaultCase):
    """A vault opened on its own in Claude Code or Codex."""

    def git_out(self, *args):
        return subprocess.run(["git", *args], cwd=self.v, capture_output=True, text=True).stdout

    def test_assistant_files_are_made_and_not_versioned(self):
        for name in ("AGENTS.md", "CLAUDE.md", ".andrea/andrea.py", ".claude/settings.json",
                     ".claude/skills/content-build/SKILL.md", ".agents/skills/vault-versions/SKILL.md"):
            self.assertTrue((self.v / name).is_file(), name)
        self.assertFalse((self.v / ".claude/skills/project-init").exists())
        tracked = self.git_out("ls-files")
        for name in ("AGENTS.md", "CLAUDE.md", ".claude", ".agents", ".andrea/andrea.py"):
            self.assertNotIn(name, tracked)
        self.assertIn(ROOT.as_posix(), (self.v / "AGENTS.md").read_text("utf-8"))
        json.loads((self.v / ".claude/settings.json").read_text())
        for skill in (self.v / ".claude/skills").glob("*/SKILL.md"):
            text = skill.read_text("utf-8")
            self.assertNotIn("vaults/<name>", text)
            self.assertNotIn("engine/andrea.py", text)
            for ref in re.findall(r"`([A-Za-z]:/[^`]+|/[^`]+)`", text):
                if ref.startswith(ROOT.as_posix()):
                    self.assertTrue(Path(ref).exists(), ref)
            self.assertEqual(text, (self.v / ".agents/skills" / skill.parent.name / "SKILL.md")
                             .read_text("utf-8"))

    def test_launcher_runs_commands_for_this_vault(self):
        if not shutil.which("uv"):
            self.skipTest("uv is missing")
        (self.v / "1-Materials/a.md").write_text("Le frazioni equivalenti hanno lo stesso valore.")

        def launch(*args):
            r = subprocess.run([sys.executable, ".andrea/andrea.py", *args], cwd=self.v,
                               capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            return r.stdout

        launch("ingest")
        self.assertIn("S-0001", launch("search", "frazioni"))
        self.assertIn("S-0001", launch("search", ".", "frazioni"))
        self.assertIn(str(self.v.resolve()), launch("status"))

    def test_outdated_files_are_noticed_and_refreshed(self):
        sys.path.insert(0, str(ROOT / "engine"))
        import andrea
        vault = self.v.resolve()
        self.assertEqual(andrea.stale_agent_files(vault), [])
        (self.v / "AGENTS.md").write_text("old")
        (self.v / ".claude/skills/old-skill").mkdir()
        self.assertIn("run `refresh`", self.run_ok("status"))
        before = self.git_out("rev-parse", "HEAD")
        self.run_ok("refresh")
        self.assertEqual(andrea.stale_agent_files(vault), [])
        self.assertFalse((self.v / ".claude/skills/old-skill").exists())
        self.assertEqual(self.git_out("rev-parse", "HEAD"), before)

    def test_going_back_keeps_current_assistant_files(self):
        self.draft("x")
        self.run_ok("save", "draft")
        agents = (self.v / "AGENTS.md").read_bytes()
        self.run_ok("restore", "milestone-001-new-vault", "--yes")
        self.assertEqual((self.v / "AGENTS.md").read_bytes(), agents)
        self.assertTrue((self.v / ".andrea/andrea.py").is_file())

    def test_older_vault_gets_files_with_refresh(self):
        for name in ("AGENTS.md", "CLAUDE.md", ".andrea/andrea.py"):
            (self.v / name).unlink()
        shutil.rmtree(self.v / ".claude")
        shutil.rmtree(self.v / ".agents")
        ignore = self.v / ".gitignore"
        ignore.write_text(ignore.read_text().split("# Assistant files")[0])
        self.run_ok("save", "old vault")
        self.run_ok("refresh")
        self.assertTrue((self.v / "AGENTS.md").is_file())
        self.assertEqual(self.git_out("status", "--porcelain"), "")


class LargeSourceTest(VaultCase):
    def book(self, n=60):
        words = ["fractions equivalent value " * 20 if i < 30 else "geometry right triangles " * 20
                 for i in range(1, n + 1)]
        pages = [f"Page {i} {w}" for i, w in enumerate(words, 1)]
        return make_book(pages, [(3, 0, "1 Fractions"), (5, 1, "1.1 Equivalent"), (30, 0, "2 Geometry")],
                         labels_from=3)

    def test_chapters_printed_pages_and_contents_page(self):
        out = self.add("Big book.pdf", self.book())
        self.assertIn("pages 26-50 of 60", out)
        self.assertIn("contents found: 2 chapters", out)
        hit = json.loads(self.run_ok("search", "triangles", "--json", "--limit", "1"))["passages"][0]
        self.assertEqual((hit["page"], hit["label"], hit["section"]), (30, "28", "2 Geometry"))
        self.assertIn("#page=30|Big book, p. 28]]", hit["citation"])
        row = json.loads(self.run_ok("read", "--source", "S-0001", "--pages", "6", "--json"))["passages"][0]
        self.assertEqual(row["section"], "1 Fractions > 1.1 Equivalent")
        note = (self.v / "2-Knowledge/Sources/S-0001 Big book.md").read_text("utf-8")
        self.assertIn("[[1-Materials/Big book.pdf#page=30|2 Geometry]], p. 28 (PDF page 30)", note)
        self.assertIn("  - [[1-Materials/Big book.pdf#page=5|1.1 Equivalent]]", note)
        self.run_ok("check")
        self.assertNotIn("Sources", self.run_ok("check"))

    def test_plan_follows_chapters_and_remembers(self):
        self.add("Big book.pdf", self.book())
        parts = json.loads(self.run_ok("plan", "--json"))["parts"]
        self.assertEqual([(p["first_page"], p["last_page"]) for p in parts], [(1, 2), (3, 29), (30, 60)])
        self.assertEqual(parts[2]["title"], "2 Geometry")
        self.assertEqual(parts[2]["printed"], "28-58")
        self.run_bad("plan", "--done", "S-0001:p1-99")
        self.run_ok("plan", "--done", parts[1]["id"])
        self.assertIn("1 of 3 parts", self.run_ok("plan"))
        self.assertEqual(len(json.loads(self.run_ok("plan", "--pending", "--json"))["parts"]), 2)
        (self.v / "2-Knowledge/Frazioni.md").write_text("Note")
        sys.path.insert(0, str(ROOT / "engine"))
        import andrea
        self.assertIn("2 part(s) left", andrea.vault_status(self.v.resolve())[1])

    def test_large_chapters_are_split(self):
        sys.path.insert(0, str(ROOT / "engine"))
        import andrea
        self.add("Big book.pdf", self.book())
        parts = andrea.plan_parts(self.v.resolve(), unit_chars=12000)
        self.assertTrue(all(p["chars"] <= 12000 for p in parts))
        self.assertTrue(any(p["title"].startswith("2 Geometry (part 1 of") for p in parts))
        pages = [pg for p in parts for pg in range(p["first_page"], p["last_page"] + 1)]
        self.assertEqual(pages, list(range(1, 61)))

    def test_read_by_pages_and_skip(self):
        self.add("Big book.pdf", self.book())
        ids = [p["id"] for p in json.loads(self.run_ok("read", "--source", "S-0001", "--pages", "10-14",
                                                         "--json"))["passages"]]
        self.assertEqual([int(i.split("-p")[1][:4]) for i in ids], [10, 11, 12, 13, 14])
        rest = json.loads(self.run_ok("read", "--source", "S-0001", "--pages", "10-14", "--skip", "3",
                                      "--json"))["passages"]
        self.assertEqual([p["id"] for p in rest], ids[3:])
        self.run_bad("read", "--pages", "1-3")
        self.run_bad("read", "--source", "S-0009")
        self.assertIn("Nothing found", self.run_ok("search", "triangles", "--source", "S-0001", "--pages", "1-20"))

    def test_interrupted_reading_continues(self):
        sys.path.insert(0, str(ROOT / "engine"))
        import andrea
        path = self.v / "1-Materials/Big book.pdf"
        path.write_bytes(self.book())
        cache = Path(self.tmp.name) / "cache.jsonl"
        real, calls = andrea.extract_pypdf, []

        def broken(p, first=1, last=None, reader=None):
            calls.append(first)
            if len(calls) == 2:
                raise RuntimeError("power cut")
            return real(p, first, last, reader)

        andrea.extract_pypdf = broken
        try:
            with self.assertRaises(RuntimeError):
                andrea.extract(path, "basic", False, True, cache)
        finally:
            andrea.extract_pypdf = real
        self.assertEqual(len(cache.read_text().splitlines()), 25)
        calls.clear()

        def counting(p, first=1, last=None, reader=None):
            calls.append(first)
            return real(p, first, last, reader)

        andrea.extract_pypdf = counting
        try:
            _, pages, _ = andrea.extract(path, "basic", False, True, cache)
        finally:
            andrea.extract_pypdf = real
        self.assertEqual(calls, [26, 51])
        self.assertEqual(pages, andrea.extract(path, "basic", False, True)[1])

    def test_unfinished_reading_is_not_versioned(self):
        self.add("Big book.pdf", self.book())
        self.assertIn("/.andrea/reading/", (self.v / ".gitignore").read_text())
        self.assertFalse(any((self.v / ".andrea/reading").glob("*")))


class GuideTest(VaultCase):
    NOTES = "# Frazioni\n\nVedi libro p. 3.\n\n## Equivalenti\n\nStesso valore, pagina 5.\n"

    def setUp(self):
        super().setUp()
        (self.v / "1-Materials/fontine").mkdir()
        (self.v / "1-Materials/fontine/frazioni.md").write_text(self.NOTES, encoding="utf-8")
        self.add("book.pdf", make_pdf(["Equivalent fractions have the same value"]))

    def test_guides_are_found_but_never_cited(self):
        self.run_bad("guides", "--add", "../x")
        self.run_bad("guides", "--add", "1-Materials")
        self.assertIn("1 prepared file", self.run_ok("guides", "--add", "1-Materials/fontine"))
        hits = json.loads(self.run_ok("search", "equivalenti", "--json"))["passages"]
        guide = [h for h in hits if h.get("guide")][0]
        self.assertIsNone(guide["citation"])
        self.assertEqual(guide["section"], "Frazioni > Equivalenti")
        self.assertIn("cite: none: earlier notes", self.run_ok("search", "equivalenti"))
        pid = guide["id"]
        self.draft(f"Claim [[1-Materials/fontine/frazioni.md|x]] %%{pid}%%")
        self.assertIn("cites earlier notes", self.run_bad("check"))
        self.assertIn("earlier notes", self.run_bad("approve", "3-Drafts/Lezione.md"))

    def test_guides_come_first_in_the_plan(self):
        self.run_ok("guides", "--add", "1-Materials/fontine")
        parts = json.loads(self.run_ok("plan", "--json"))["parts"]
        self.assertEqual([p["guide"] for p in parts], [True, False])
        self.assertIn("to do  guide ", self.run_ok("plan"))
        self.run_ok("guides", "--remove", "1-Materials/fontine")
        self.assertIn("No folders", self.run_ok("guides"))


class StatusTest(VaultCase):
    """Follows one vault from empty to draft and checks the suggested step."""

    def next_step(self):
        sys.path.insert(0, str(ROOT / "engine"))
        import andrea
        return andrea.vault_status(self.v.resolve())[1]

    def test_next_step(self):
        self.assertIn("Add files", self.next_step())
        (self.v / "1-Materials/a.md").write_text("Le frazioni equivalenti hanno lo stesso valore.")
        self.assertIn("Prepare the new", self.next_step())
        self.run_ok("ingest")
        self.assertIn("topic notes", self.next_step())
        (self.v / "2-Knowledge/Frazioni.md").write_text("Frazioni " + self.cite())
        self.assertIn("Ask for a lesson", self.next_step())
        self.draft("Lezione " + self.cite())
        self.assertIn("Review Lezione.md", self.next_step())
        self.draft("%%S-0001-p0001-00000000%%")
        self.assertIn("Fix the problems", self.next_step())


class RepoTest(unittest.TestCase):
    def test_reused_files_are_unchanged_and_licensed(self):
        wheels = ROOT / "wheels"
        sums = json.loads((wheels / "checksums.json").read_text())
        self.assertEqual(sorted(sums), sorted(p.relative_to(wheels).as_posix() for p in wheels.glob("*/*")))
        for name, sha in sums.items():
            self.assertEqual(hashlib.sha256((wheels / name).read_bytes()).hexdigest(), sha, name)
        for folder in (p for p in wheels.iterdir() if p.is_dir()):
            self.assertTrue((folder / "LICENSE").exists())
        skill = (ROOT / ".claude/skills/content-build/SKILL.md").read_text("utf-8")
        for name in re.findall(r"`((?:teaching|tutor)-skills/[\w-]+\.md)`", skill):
            self.assertTrue((wheels / name).exists(), name)

    def test_skills_match_and_are_valid(self):
        a, b = ROOT / ".claude/skills", ROOT / ".agents/skills"
        names = sorted(p.name for p in a.iterdir())
        self.assertEqual(names, sorted(p.name for p in b.iterdir()))
        for n in names:
            self.assertTrue(filecmp.cmp(a / n / "SKILL.md", b / n / "SKILL.md", shallow=False))
            self.assertIn(f"name: {n}\n", (a / n / "SKILL.md").read_text("utf-8"))
            left = {p.relative_to(a / n) for p in (a / n).rglob("*") if p.is_file()}
            right = {p.relative_to(b / n) for p in (b / n).rglob("*") if p.is_file()}
            self.assertEqual(left, right)
            for name in left:
                self.assertEqual((a / n / name).read_bytes(), (b / n / name).read_bytes())
        json.loads((ROOT / ".claude/settings.json").read_text())


if __name__ == "__main__":
    unittest.main()
