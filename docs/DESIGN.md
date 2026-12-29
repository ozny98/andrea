# Design

## Flow
| Step | Skill | Result |
| --- | --- | --- |
| 1 | `project-init` | Vault with guidelines and its own Git history |
| 2 | `vault-knowledge-bootstrap` | Searchable passages, topic notes, test questions, first milestone |
| 3 | `content-build` | Cited drafts, approval, Word export, learned preferences |
| Any time | `vault-versions` | Milestones, history, going back |

## Decisions
- **Large sources are split into parts by chapter**, so each helper agent reads a manageable piece, and finished parts are remembered between sessions. The engine finds chapters and printed page numbers; Claude only does the understanding.
- **Earlier notes are guides, never evidence.** They speed up mapping, but citations always point to the materials.
- **A vault can be opened on its own.** `init` and `refresh` write `AGENTS.md`, `CLAUDE.md`, the vault skills and `.andrea/andrea.py`, which finds the engine. They are made from the toolkit, so the vault's history ignores them and going back never restores old instructions.
- **Reuse first.** andrea is the layer that joins existing tools; see `wheels/README.md`.
- **uv handles installation**, so users don't manage Python or libraries.
- **Always one next step.** `status` works out where the user is and what to do next.
- **The vault is a separate Git repository** inside `vaults/`, so undoing a lesson never changes the toolkit. No remote is created.
- **Extracted text is versioned with the notes.** Going back restores notes and their evidence together. Originals are not versioned, because they are large and may be copyrighted.
- **A citation ID contains source, page and a hash of the text.** If the text changes, `check` reports the citation instead of letting it point to something else.
- **The search index is rebuilt in memory on every search**, so it can't go out of date. Revisit if collections become slow.
- **Going back adds a new version** and saves current work first, so it can be undone.
- **Learning is explicit.** Improvements are rules in `Guide/Preferences.md`, accepted by the user and covered by milestones. Skills don't rewrite themselves.
- **Milestones are checked.** One is refused if citations break, approved work changed, or search quality fell.

## What is tested
The automated tests cover setup, reading PDF and text files, search, citations, approval, export, milestones and going back, on small files.

Docling was installed and tried on a small Word file. If it fails on a PDF, basic reading takes over with a warning.

Not yet tested: Docling on PDFs (its models could not be downloaded in the test environment), Windows and macOS, real textbooks, the skills in live Claude Code and Codex sessions, and the quality of lessons. The rules in `.claude/settings.json` (run andrea without repeated prompts, always ask before approving or going back, no direct edits to approved work) are for Claude Code only and are not yet tested live; `check` finds changed approved files in both tools.

## Limits
- `check` confirms that a cited passage exists, not that it supports the sentence.
- The quality score measures search, not teaching quality.
- Page numbers are PDF page positions, which may differ from printed ones.
- Search is by words. Synonyms and translations depend on the topic notes.

## Next
1. Try it with three teachers and their own files, without help.
2. Compare Docling and basic reading on real mathematics pages.
3. Record how many corrections each lesson needed, and compare between milestones.
4. Give the same chapter and request to andrea, Gemini Notebook and tutor-skills. If andrea wins on nothing, use the better tool.
