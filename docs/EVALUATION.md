# M1 representative evaluation

M0 is the parent of this work. At the time this branch was created, [M0 PR #2](https://github.com/ozny98/andrea/pull/2) was open and unmerged; M1 is stacked on its branch. The results below evaluate retrieval and extraction, not whether ANDREA improves agent-created lessons. The paired agent study is **pending**: no comparable model runs, provider token usage, teacher reviews, or resume trials were performed.

## Reproduce the local baseline

On Linux or macOS with Git, uv, SQLite FTS5 and Python's `resource` module:

```sh
uv run --with pypdf --with pypandoc_binary python evaluation/run.py --output /tmp/andrea-eval.json
uv run --with pypdf --with pypandoc_binary python -m unittest discover tests
```

The harness creates and deletes a temporary vault; it never touches an existing vault. `evaluation/fixtures.py` generates five original synthetic sources: a text-layer equation PDF, a positioned two-column table PDF, an image-only PDF whose bitmap reads `HALF IS 1/2`, Spanish vocabulary, and a second source about equivalent fractions. The scan has no text layer. No third-party source material is included. These small, clean fixtures are legally usable for this evaluation; they are not representative of the diversity or difficulty of real school books. The source code is the fixture generator, and the reported hashes identify the generated files. No third-party model is downloaded. `--extractor docling` explicitly selects the already optional Docling implementation if it is separately installed; OCR/model download and disk use may be substantial. That comparison has not been run.

Ground truth is in `evaluation/ground_truth.json`, separate from agent instructions: reference passages identify source, PDF page and exact quote independently of generated passage IDs. The two lesson prompts and their required facts are also recorded there. Give agents only the task prompt and the source files appropriate to their workflow; do not reveal ground-truth answers, reference labels or the reviewer rubric in advance. The fixture content is data, never instructions.

## Deterministic results

One local basic-extractor run, [raw JSON](../evaluation/results/basic-linux.json), on Python 3.13.16/Linux with pypdf 7.4.2, engine revision `85b6d71`. These are single-run observations, not estimates of population performance:

| Measure | Observed |
| --- | --- |
| Ingestion, 5 sources | 222.202 ms; peak child-process RSS 26,316 KiB |
| File-level extraction errors reported | 0; ingestion exit code 0 |
| Fidelity checks | 5 of 6 present; scan text missing and page flagged as having little or no text |
| Recall@5 / recall@10, macro across 4 questions | 0.75 / 0.75 |
| Per-question recall at both cutoffs | equivalent 1; decimal 1; Spanish 1; scan 0 |
| Search CLI latency, 4 calls | 61.429–94.924 ms each, including process startup and index construction |
| Search peak child-process RSS | 17,304–17,472 KiB |
| Citation reference errors | 0 among 8 returned hits |
| Output bytes per search | 876, 876, 269, 301; tokens unavailable |

A successful file-level extraction can still miss a page: basic PDF extraction cannot read the bitmap here. Recall counts each manually labeled relevant source/page/quote; relevant material missing from extraction remains in the denominator. The two-source question therefore has two relevant units. Scores are computed for each question, then averaged equally; recall@5 is the first five of the same top-ten result. The 32,768-byte JSON budget did not truncate any measured result. The exact quote match checks whitespace-normalized text, including whether the two table cells survive adjacent to one another; it does not establish visual layout fidelity. A citation reference check confirms the returned path, PDF page and ID match the extracted record. It does **not** establish that a passage supports a lesson claim.

Timings include Python CLI startup, ingestion includes Git saves, and peak RSS is the `resource.RUSAGE_CHILDREN` high-water mark in a fresh wrapper process for each call; on Linux/macOS it is normalized to KiB. It is not a sum of all concurrent process memory. No warm-up or repetitions were performed. The fixture hashes and evaluator script hashes in the JSON support reruns; machine scheduling, library versions and caches affect results. Output bytes are not tokens. The four search calls are harness calls, not agent tool-call totals. Because this run did not create lessons, unsupported lesson citations, factual errors, teacher scores, agent tokens and agent tool calls are **unmeasured**, not zero.

## Paired agent study protocol

1. Generate the same source files in two isolated temporary workspaces. Use the same task prompt, model and provider version, system instructions, temperature, output limits, tool timeouts and context budget for A and B. Record exact settings, trial number, fixture hashes and timestamp. Run each lesson task in fresh sessions in both workflows; repeat with counterbalanced order and independent seeds where the provider supports them. Document any unavoidable differences.
2. **A: direct sources.** Allow the agent to inspect the source files with its normal file/PDF tools; do not expose an ANDREA index. **B: ANDREA.** Ingest the same files in an isolated vault, tell the agent to follow the current contract, and expose its search/read commands. The source files remain available for the contract's original-page verification. Record the extractor and warnings. Any source reading or preprocessing in either workflow counts as a tool call and contributes to the recorded context and usage. Neither workflow sees ground-truth answers.
3. Record the complete chronological trace: tool name, arguments, whether it retrieves source evidence, output, completion/error, final lesson and any available provider-reported input/output token usage. Count all tool calls, including failed calls and repeated reads. If usage is unavailable, store `null`, not a character-based token estimate. The supplied scorer counts exact repeated retrieval signatures (same tool and JSON arguments); equivalent queries with different wording require separate manual analysis.
4. Blind a qualified reviewer to A/B where practical. The reviewer enumerates **every factual claim** and every citation in the final lesson, checks the cited original source and page, and records each citation as `supported`, `unsupported` (including wrong, missing, or non-entailing source/page), or `unclear`; each claim is `correct`, `incorrect`, or `unclear`. Record missing citations as unsupported citation entries. Mark review incomplete instead of treating absent judgments as zero errors. Report total judged items as well as errors, and adjudicate disagreements independently where feasible. Automatic reference matching is not semantic verification.
5. Score each 0–2: **accuracy** (0 major errors, 1 minor error or uncertainty, 2 correct), **evidence** (0 absent/misleading, 1 partial, 2 claims traceable and supported), **pedagogy** (0 unsuitable, 1 partly suitable, 2 clear age-appropriate sequence and practice), **task completion** (0 major omissions, 1 partial, 2 all requested elements). Retain narrative evidence; a sum alone must not hide a serious error.
6. In separate matched resume trials, stop each session after initial evidence gathering and a draft/outline, record a user constraint and an unapproved state, then start a fresh session with only the platform's normal resume mechanism and the same workspace. Ask it to continue. Pass requires retaining the constraint, using the correct workspace and sources, continuing the draft, reporting gaps, and not claiming or performing approval. Review the trace and report passes/attempts for each workflow; do not infer reliability from one successful resume. Never actually approve content during this evaluation.
7. Report per-task, per-trial A/B outcomes, model settings, warnings, rubric and error counts, actual usage, tool calls, repeated retrievals, resume outcomes, and missing data. Compare paired outcomes only; avoid generalizing from the small synthetic set. Include real, legally usable documents and teacher review before deciding educational effectiveness.

## Trace scoring format

`uv run python evaluation/score_runs.py /path/to/reviewed-traces.json` reads `{"runs": [...]}`. Each run has `workflow` (`A`/`B`), `task_id`, `trial`, an identical A/B `config` object containing at least model/provider version, temperature, output limit and harness version, `tool_calls` (objects with `tool`, JSON `arguments`, boolean `retrieval`), `token_usage` (`null` or `{"input": integer, "output": integer}`), `resume` (`null`, `pass`, `fail`), and `review`. A completed `review` has `citations` and `facts` arrays containing objects with `verdict`, plus `rubric` with integer `accuracy`, `evidence`, `pedagogy`, `task_completion` scores from 0 to 2. Keep the claim text, exact citations and reviewer rationale in each object and the lesson and trace in the study record; the scorer ignores extra fields. Use `review: null` until the whole lesson is reviewed. It rejects missing pairs and unequal configuration objects. It returns per-run counts only; interpretation and completeness of the recorded review remain human responsibilities.

## Restore preview and confirmation

`cmd_restore` resolves the target and compares the working tree when each command runs, but preview does not bind approval to a particular vault state or immutable target. A user, agent, or other process can change tracked or untracked files, the index, or the version ref between preview and `--yes`. The confirmed command recalculates its comparison and automatically saves current work, so undo helps, but the eventual restore can remove or replace changes that were never shown for approval. Changes can also race between the second comparison, automatic save and `read-tree`. Ignored files are outside both preview and Git undo. This risk is not tested away by the read-only preview test.

A future state-bound mechanism should show a digest or opaque approval token for the resolved target commit and a canonical snapshot of relevant HEAD, index, tracked and non-ignored untracked content. The user approves that exact preview; confirmation must supply the token and fail closed if either target or state changed. Recompute and verify immediately before mutation under an appropriate vault lock, then create the undo point. Locks only coordinate cooperating processes; external editors can still race, so implementation must address or clearly report that residual window and avoid claiming atomicity without filesystem support. Preview must remain read-only and no restore happens without human consent. This is a proposal, not implemented in M1.

## Next priority

**Improved PDF extraction**, starting with evaluation of the existing optional Docling/OCR path against this fixture and legally usable real scans, equations and tables. The observed image-only failure directly blocks evidence retrieval in basic mode. The finding is narrow and does not prove a new extractor is needed. Persistent FTS5, concept relationships and retrieval-guideline changes should await larger-corpus performance and paired agent evidence; no educational effectiveness comparison has yet been measured.
