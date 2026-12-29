# Engineering audit

Audit of the original implementation; references point to the current files. Baseline: 14 tests passed with `uv run --with pypdf --with pypandoc_binary python -m unittest discover tests` (two Pandoc TeX warnings). The mirrored skills matched. No existing vault was inspected.

## Existing capabilities

Vault setup, basic PDF/text extraction and optional Docling, page-scoped passage IDs, lexical search, citations, draft checking, approval and export, Git milestones and undo, and a status-driven workflow are implemented. Claude Code imports AGENTS.md; Codex has a mirror of the four skills. Original materials and exports are ignored by vault Git; extracted material is versioned.

## Verified defects in the baseline

- Restore preview called `save` before checking `--yes`, staging and committing current work while claiming nothing changed. Fixed in `engine/andrea.py` `cmd_restore`; the regression test snapshots all vault and Git files.
- JSON retrieval, output budgets, and an honest result-limit indication were absent; `read` silently stopped after 20 IDs. The new JSON interface addresses these gaps without changing the existing text interface (`cmd_search`, `cmd_read`).
- Citations to files whose names contain `#`, `|`, `^`, `[`, `]` or `%` were always reported as broken. Fixed: such files get an encoded standard link (`cite`, `CITE_LINK_RE`).
- Renaming a source file made every citation to it fail `check`. Fixed: `ingest` updates links in notes and drafts; approved work is not edited and its old links stay valid, with a warning.
- A deleted source stayed searchable, with no way to remove it. Fixed: `remove`, which previews first. Earlier saved versions still contain its text.
- Text-mode `read` dropped IDs after the 20th without saying so. Fixed: it lists them.

## Architectural limitations and hypotheses

- `load_passages` loads all extracted passages and `search` builds an in-memory FTS5 index on every query. This is verified in `engine/andrea.py`; whether it is a practical bottleneck for real collections requires larger benchmarks.
- Passage IDs contain a truncated text hash and page/source identifier. Re-extraction that changes text invalidates citations; collision risk exists in principle but has not been measured. Citation checking verifies identity and page, not entailment.
- The skills and Claude permission settings guide agents, but live enforcement in Claude Code and Codex has not been verified. Claude settings are not Codex permissions.
- Human edits can be checked for approval integrity but are not semantically merged automatically. Original materials are outside vault history; users need backups.

## Security and integrity

Source material can contain hostile instructions; skills direct agents to treat it as data. This is behavioral guidance, not a sandbox. Extracted source text is stored in Git history, and selected text is sent to the configured AI service. `check_vault` detects changes to approved files; it cannot prevent direct filesystem changes. Restore is a deliberate vault-wide mutation after confirmation and saves an undo point. Git history can retain removed sensitive material. Do not upload vaults without explicit permission.

## Retrieval and context opportunities

Search currently rebuilds an index and loads all passages internally. JSON search now returns snippets and identifiers, followed by selected full passage reads, with explicit UTF-8 output budgets. Character or byte counts are not token counts. Deterministic output limits avoid requiring an agent to ingest a whole document, but do not bound internal indexing memory.

## Priorities

1. Keep restore previews read-only and preserve undo (implemented).
2. Provide bounded, traceable retrieval and a shared agent contract (implemented).
3. Evaluate real workloads before introducing an incremental FTS5 index; retain invalidation and recovery tests.
4. Improve educational validation and measure evidence quality with teacher-reviewed fixtures.

## Future roadmap (not implemented)

- Persistent incremental SQLite FTS5 index, with reliable invalidation and recovery.
- Stable concept identifiers and typed relationships.
- Source-to-concept-to-lesson dependency tracking.
- Obsidian YAML properties and Bases dashboards.
- Subject-specific educational validation.
- Large-document benchmarks and representative corpora.
- Agent Skill evaluation fixtures across supported agents.
- Optional semantic search only if evaluated lexical retrieval warrants it.
- Storage and Git-history growth strategy, including sensitive-data retention.

## Measurements

See `docs/MEASUREMENTS.md` for the synthetic baseline and post-change comparison and the exact fixture procedure. These numbers are local observations, not estimates of token savings or production performance.
