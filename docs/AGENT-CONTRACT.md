# Agent contract

Rules shared by every skill and assistant. Open it when a skill points here, and read only the section you need.

"Enforced" means that the engine refuses. Everything else depends on the assistant following it.

## Choose one skill
| Situation | Skill |
| --- | --- |
| No vault yet | `project-init` |
| New or changed files in `1-Materials` | `vault-knowledge-bootstrap` |
| Create, change, approve or export a lesson or exam | `content-build` |
| Undo, history, milestone | `vault-versions` |

If it isn't clear, run `status` and follow its `NEXT` line. Open another skill only when the task moves on to it.

## What each command may change
| Effect | Commands |
| --- | --- |
| Reads only | `status`, `sources`, `search`, `read`, `check`, `history`, `quality`, `restore` and `remove` without `--yes` |
| Adds and saves a version | `init`, `ingest`, `save`, `milestone` |
| Adds without saving a version | `quality --add`, `export` (replaces an earlier Word file with the same name) |
| Needs the user's clear yes for that item | `approve`, `approve --replace`, `approve --no-sources`, `restore --yes`, `remove --yes`, `milestone --force` |

Write by hand only in `2-Knowledge`, `3-Drafts` and `Guide`. Never write in `1-Materials`, `4-Approved` or `.andrea`.

Enforced: approval is refused if citations are broken; replacing approved work needs `--replace`; `check` reports approved files changed by hand. The engine can't tell who typed a command, so the yes itself is not enforced. Claude Code also asks before `approve`, `restore` and `remove`; Codex uses its own settings.

## Find evidence
1. Start from `2-Knowledge/Map.md` and the topic notes that match. They list other names to search for.
2. `search "<vault>" "<words>" --json` returns short extracts. Try synonyms and the language of the materials before deciding that something is missing.
3. Choose the useful passages, then `read "<vault>" <id> <id> --json`.
4. If `truncated` is true, the answer is incomplete. Narrow the search, or read the `omitted` IDs in another call. Never present it as complete.

Stop when every planned claim and exercise has support, or when two differently worded searches add nothing new. Then tell the user what is missing.

**Keep context small.** Don't open `.andrea/passages` or whole originals, except for the page checks in `vault-knowledge-bootstrap`. Don't read the same passage twice, regenerate unchanged work, or load a guide the task doesn't need.

## Output formats
With `--json`, `search` and `read` print one JSON object. `--max-chars` limits its whole length in characters (12000 if not set, at least 500). Characters are not tokens. Passages are never cut.

**`andrea.search/1`**
| Field | Meaning |
| --- | --- |
| `query`, `limit`, `max_chars` | What was applied. `limit` is at most 30 |
| `matched`, `returned`, `omitted` | Passages found, shown, and not shown |
| `truncated`, `truncated_by` | Whether some were left out, and why: `limit`, `max_chars` |
| `results[]` | `passage_id`, `source_id`, `path`, `page`, `cite`, `text_chars`, `snippet`; best first |

**`andrea.read/1`**
| Field | Meaning |
| --- | --- |
| `max_chars`, `returned`, `truncated`, `truncated_by` | As above. At most 20 passages per call |
| `omitted` | IDs that exist but were not shown; ask again for these |
| `missing` | IDs that don't exist |
| `passages[]` | `passage_id`, `source_id`, `path`, `page`, `cite`, `text`; in the order asked |

**`andrea.error/1`**: `error`, a sentence. The exit code is 0 for success, 1 for a problem (including any `missing` ID) and 2 for a wrongly typed command. A change to these fields gets a new number.

## Cite
- Copy `cite` exactly. Never build or edit a citation or page number.
- Put it directly after the claim it supports, and only if the passage says so. `check` confirms that the passage exists, not that it supports the claim.
- Mark anything else **"Not from your materials"**.

## When something fails
- `PROBLEM` or `error`: the message says what to do. Fix the cause; don't repeat the same command unchanged.
- Retry once only for a download or connection error.
- Missing passage ID: the source has changed. Search again and renew the citation.
- Never use `--force`, `--replace` or `--no-sources`, or edit engine files, just to get past a refusal.
- Still blocked: tell the user in plain words what works, what doesn't, and the choice they have.

## Continue in a new session
Don't rely on chat history. Run `status`, then open the newest draft if work was in progress. Saved versions (`history`) show the last finished step, and `ingest` skips files already prepared. A draft holds its agreed outline until it is written, so a new session can carry on from it.
