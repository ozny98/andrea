---
name: vault-versions
description: Save milestones, show history, undo mistakes or go back to an earlier vault version. Use when the user says undo, go back, something broke, it was better before, or save this version.
---

Follow `docs/AGENT-CONTRACT.md` for shared agent rules.
# Versions and milestones

Commands: `uv run engine/andrea.py <command> "vaults/<name>"`. Say "saved version" and "milestone", not commit or tag.

**Save a milestone:** `milestone "vaults/<name>" "<what works now>"`. It is refused if citations or approved files have problems, or if search quality fell. Explain the reason and help fix it. Use `--force` only if the user accepts the named problem.

**Go back:**
1. Run `history` and help the user choose by date and description.
2. Run `restore "vaults/<name>" <version>`. This only previews.
3. Explain what would change and wait for a yes.
4. Run it again with `--yes`, then `check`. Mention that going back can itself be undone.

If only one document is wrong, don't restore everything: recover that file's earlier text with `git show <version>:<path>`, and save it as a new draft.

Versions include notes, drafts, approved work, preferences and extracted text. They don't include the original files in `1-Materials` or Word exports. Never use `git reset --hard`, `git clean`, force-push or delete milestones. Never upload the vault without asking: it contains text from the user's materials.
