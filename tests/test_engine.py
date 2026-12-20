import filecmp
import hashlib
import json
import re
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
        self.run_bad("approve", self.draft("B " + self.cite()))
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

    def many(self, count=40):
        for i in range(count):
            (self.v / f"1-Materials/f{i:02d}.md").write_text(
                f"Le frazioni, esempio {i}: " + "perché " * 60, encoding="utf-8")
        self.run_ok("ingest")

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
        m = self.v / "1-Materials"
        self.run_ok("approve", self.draft("Approved " + self.cite("fractions"), "ok.md"))
        approved = (self.v / "4-Approved/ok.md").read_bytes()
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
        before = self.snapshot()
        self.assertIn("3-Drafts/Lezione.md", self.run_ok("remove", "S-0002"))
        self.assertEqual(self.snapshot(), before)
        self.run_ok("remove", "S-0002", "--yes")
        self.assertIn("Nothing found", self.run_ok("search", "geometria"))
        self.assertIn("no longer exists", self.run_bad("check"))
        self.assertIn("No test questions", self.run_ok("quality"))
        self.assertIn("S-0003", self.add("c.md", "Probabilità degli eventi indipendenti"))
        (self.v / "3-Drafts/Lezione.md").unlink()
        self.run_ok("milestone", "clean")

    def test_json_search_then_read_keeps_citations(self):
        self.add("book.pdf", make_pdf(["Nothing here to find", "Equivalent fractions have the same value"]))
        found = json.loads(self.run_ok("search", "fractions", "--json"))
        self.assertEqual((found["schema"], found["matched"], found["truncated"]),
                         ("andrea.search/1", 1, False))
        hit = found["results"][0]
        self.assertEqual((hit["source_id"], hit["page"]), ("S-0001", 2))
        got = json.loads(self.run_ok("read", hit["passage_id"], "--json"))["passages"][0]
        self.assertEqual(got["text"], "Equivalent fractions have the same value")
        self.assertEqual(got["cite"], hit["cite"])
        self.assertIn(hit["cite"], self.run_ok("search", "fractions"))
        self.run_ok("approve", self.draft("A " + got["cite"]))
        self.run_ok("check")

    def test_json_limits_are_kept_and_reported(self):
        self.many()
        full = json.loads(self.run_ok("search", "frazioni", "--json", "--limit", "10", "--max-chars", "50000"))
        self.assertEqual((full["matched"], full["returned"], full["omitted"], full["truncated_by"]),
                         (40, 10, 30, ["limit"]))
        ids = [r["passage_id"] for r in full["results"]]
        for size in (500, 900, 2000, 4000):
            out = self.run_ok("search", "frazioni", "--json", "--limit", "10", "--max-chars", str(size))
            self.assertLessEqual(len(out.rstrip("\n")), size)
            part = json.loads(out)
            self.assertEqual(part["results"], full["results"][:part["returned"]])
            self.assertEqual(part["matched"], part["returned"] + part["omitted"])
            self.assertTrue(part["truncated"])
            if part["returned"] < 10:
                self.assertIn("max_chars", part["truncated_by"])
            self.assertEqual(out, self.run_ok("search", "frazioni", "--json", "--limit", "10",
                                              "--max-chars", str(size)))
        out = self.run_ok("read", *ids, "--json", "--max-chars", "2000")
        self.assertLessEqual(len(out.rstrip("\n")), 2000)
        part = json.loads(out)
        self.assertEqual([p["passage_id"] for p in part["passages"]] + part["omitted"], ids)
        self.assertTrue(0 < part["returned"] < 10)
        self.assertEqual(part["passages"][0]["text"].count("perché"), 60)

    def test_read_never_drops_passages_silently(self):
        self.many(25)
        ids = [r["passage_id"] for r in json.loads(self.run_ok(
            "search", "frazioni", "--json", "--limit", "25", "--max-chars", "50000"))["results"]]
        part = json.loads(self.run_ok("read", *ids, "--json", "--max-chars", "99999"))
        self.assertEqual((part["returned"], part["omitted"], part["truncated_by"]), (20, ids[20:], ["limit"]))
        self.assertIn("Not shown: " + " ".join(ids[20:]), self.run_ok("read", *ids))

    def test_missing_ids_and_json_errors(self):
        self.add()
        good = re.search(r"%%(.+)%%", self.cite()).group(1)
        bad = "S-0001-p0001-00000000"
        out = json.loads(self.run_bad("read", good, bad, "--json"))
        self.assertEqual((out["returned"], out["missing"], out["truncated"]), (1, [bad], False))
        self.assertIn("Passage not found", self.run_bad("read", bad))
        for args in (("search", "a", "--json"), ("search", "frazioni", "--json", "--max-chars", "10"),
                     ("search", "frazioni " * 200, "--json", "--max-chars", "600")):
            self.assertEqual(json.loads(self.run_bad(*args))["schema"], "andrea.error/1")
        self.run_bad("search", "frazioni", "--max-chars", "900")
        empty = json.loads(self.run_ok("search", "astronomia", "--json"))
        self.assertEqual((empty["matched"], empty["results"], empty["truncated"]), (0, [], False))

    def test_reading_commands_do_not_change_the_vault(self):
        self.add()
        pid = re.search(r"%%(.+)%%", self.cite()).group(1)
        before = self.snapshot()
        for args in (("search", "frazioni", "--json"), ("read", pid, "--json"), ("sources",),
                     ("check",), ("history",), ("quality",)):
            self.run_ok(*args)
        self.assertEqual(self.snapshot(), before)

    def snapshot(self):
        """Every file in the vault, the whole .git folder included, with its modification time."""
        return {p.relative_to(self.v).as_posix(): (p.read_bytes(), p.stat().st_mtime_ns)
                for p in self.v.rglob("*") if p.is_file()}

    def test_preview_is_read_only(self):
        self.add()
        self.run_ok("milestone", "good")
        self.draft("committed later")
        self.run_ok("save", "draft")
        (self.v / "Guide/Preferences.md").write_text("unsaved edit")
        (self.v / "3-Drafts/new.md").write_text("unsaved new file")
        (self.v / "Guide/What-to-add.md").unlink()
        subprocess.run(["git", "add", "Guide/Preferences.md"], cwd=self.v, check=True)
        before = self.snapshot()
        out = self.run_ok("restore", "milestone-002-good")
        self.assertEqual(self.snapshot(), before)
        for line in ("M\tGuide/Preferences.md", "D\t3-Drafts/new.md", "D\t3-Drafts/Lezione.md",
                     "A\tGuide/What-to-add.md"):
            self.assertIn(line, out)

    def test_restore_of_unsaved_edits_only_can_be_undone(self):
        self.add()
        self.run_ok("milestone", "good")
        pref = self.v / "Guide/Preferences.md"
        good = pref.read_text()
        pref.write_text("unsaved")
        out = self.run_ok("restore", "milestone-002-good", "--yes")
        self.assertEqual(pref.read_text(), good)
        self.run_ok("restore", re.search(r"restore (\w+)\.", out).group(1), "--yes")
        self.assertEqual(pref.read_text(), "unsaved")

    def test_restore_keeps_empty_folders(self):
        self.draft("only draft")
        self.run_ok("restore", "milestone-001-new-vault", "--yes")
        self.assertTrue((self.v / "3-Drafts").is_dir())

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
        f = self.draft("# Verifica\n\nCalcola $\\frac{1}{2}$\n\n%%teacher-only%%\n\nSOLUZIONE [[a.pdf#page=2|A, p. 2]] %%x%%")
        self.run_ok("export", f, "--student")
        self.run_ok("export", f)
        read = lambda n: pypandoc.convert_file(str(self.v / "5-Exports" / n), "plain").replace("\u00a0", " ")
        self.assertNotIn("SOLUZIONE", read("Lezione - student.docx"))
        self.assertIn("SOLUZIONE A, p. 2", read("Lezione.docx"))

    def test_materials_are_not_versioned(self):
        self.add()
        tracked = subprocess.run(["git", "ls-files"], cwd=self.v, capture_output=True, text=True).stdout
        self.assertNotIn("1-Materials", tracked)
        self.assertIn(".andrea/passages/S-0001.jsonl", tracked)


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
    def test_contract_matches_the_engine(self):
        sys.path.insert(0, str(ROOT / "engine"))
        import andrea
        contract = (ROOT / "docs/AGENT-CONTRACT.md").read_text("utf-8")
        for value in (andrea.MAX_CHARS, andrea.MIN_CHARS, andrea.MAX_RESULTS, andrea.MAX_READ):
            self.assertRegex(contract, rf"\b{value}\b")
        engine = ENGINE.read_text("utf-8")
        for schema in re.findall(r'"(andrea\.\w+/\d+)"', engine):
            self.assertIn(f"`{schema}`", contract)
        for command in re.findall(r'add\("(\w+)", cmd_', engine):
            self.assertIn(f"`{command}", contract)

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
        json.loads((ROOT / ".claude/settings.json").read_text())


if __name__ == "__main__":
    unittest.main()
