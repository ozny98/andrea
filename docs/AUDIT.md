# Audit, 20 December 2026

Reviewed at commit `9bc8d14` (v0.2). "Confirmed" means reproduced by running the engine. Line numbers refer to that commit.

## What works
Vault setup; reading PDF, text and (with Docling) Word files; page-level citations that break visibly when a source changes; approval; Word export with a pupil version; checked milestones; going back and undoing it. All 14 existing tests passed on Python 3.10.

## Confirmed defects
| # | Defect | Where | State |
| --- | --- | --- | --- |
| 1 | Previewing a restore saved the vault first, so it could create a commit | `cmd_restore`, line 160 | Fixed |
| 2 | `read` silently ignored every ID after the 20th | `cmd_read`, line 475 | Fixed: the rest are listed |
| 3 | `search --limit` above 30 was silently reduced | `cmd_search`, line 466 | Fixed: it says so |
| 4 | Going back could remove a vault folder that became empty, such as `3-Drafts` | `cmd_restore`, line 170 | Fixed |
| 5 | Citations to a file with `#` in its name, such as `C# intro.md`, are rejected by `check` | `CITE_RE`, line 36 | Fixed: these files get a standard link, encoded for special characters |
| 6 | Text of a deleted original stays searchable. `ingest` reports it, but there is no command to remove a source | `cmd_ingest`, line 414 | Fixed: `remove`. Earlier saved versions still contain the text |
| 7 | Renaming a file made every existing citation to it fail `check` | `cmd_ingest`, `check_text` | Fixed: links in notes and drafts are updated; approved work is untouched and stays valid |

## Likely problems, not reproduced
- A draft and an approved file with the same name export to the same Word file, so the second replaces the first (`cmd_export`, from reading the code).
- Standard links to files with special characters have not been clicked in Obsidian.
- Assistants may not follow the skills as written. Nothing measures this yet.

## Limits of the design
- Topics and prerequisites are plain notes. Nothing can reliably list the lessons affected by a changed source, beyond broken citations.
- The quality score measures search only: not whether a passage supports a claim, an answer is correct, or a lesson is good.
- Approval by a person can't be proved by the engine. Claude Code settings add a question; Codex depends on its own settings.

## Security and data safety
- Originals in `1-Materials` are not versioned. Users need their own copy.
- Extracted text is kept in the vault's Git history, even after a source changes. Don't publish a vault.
- Materials could contain text written to mislead an assistant. Skills say to treat it as content, which reduces the risk but doesn't remove it.
- Passages that an assistant reads are sent to its AI provider.

## Measurements
Made with `tests/measure.py` on a generated vault: Linux, 2 CPU cores, Python 3.10, middle value of 15 runs, same computer for both versions. Time includes starting Python but not `uv`.

| Vault | Version and mode | Search time | Results | Search output | Passages read | Read output |
| --- | --- | --- | --- | --- | --- | --- |
| 2,000 passages | before, text | 65 ms | 8 | 2,291 chars | 8 | 9,550 chars |
| | after, text | 68 ms | 8 | 2,291 chars | 8 | 9,550 chars |
| | after, JSON | 68 ms | 8 | 3,350 chars | 8 | 10,371 chars |
| | after, JSON, 3,000 max | 67 ms | 7 | 2,967 chars | 2 | 2,821 chars |
| 20,000 passages | before, text | 294 ms | 8 | 2,313 chars | 8 | 9,549 chars |
| | after, text | 296 ms | 8 | 2,313 chars | 8 | 9,549 chars |
| | after, JSON | 303 ms | 8 | 3,374 chars | 8 | 10,370 chars |
| | after, JSON, 3,000 max | 299 ms | 7 | 2,991 chars | 2 | 2,820 chars |

What this shows:
- JSON is about 46% **larger** than text for the same search results. Its value is a limit that is kept and an honest report of what was left out, not smaller output.
- Speed is practically unchanged.
- At 20,000 passages of about 1,100 characters, search takes about 0.3 seconds. A saved index would add the risk of going out of date for little gain today.

Token use was not measured. Characters are only a rough stand-in, and no token saving is claimed.

## Recommendations, in order
1. Test live with real users and real PDFs, including Docling. This is the largest unknown.
2. Then the knowledge model (M1). Leave the saved index until a real vault is slow.
