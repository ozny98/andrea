# Retrieval measurements

Run `python3 benchmarks/retrieval.py` on a machine with SQLite FTS5. The fixture generates 1,000 in-memory passages of repeated synthetic text, searches `fractions` 20 times and reports median elapsed search time and the UTF-8 bytes in eight returned records. Search timing includes rebuilding the in-memory FTS5 index, but excludes process startup, file loading and output serialization. The legacy output is formatted the same way as the CLI; the JSON output uses an 8,192-byte budget. This is a microbenchmark, not a real textbook or an end-to-end CLI benchmark.

| Observation on this machine | Baseline | Post-change |
| --- | ---: | ---: |
| Median search, 20 runs | 6.596 ms | 6.699 ms |
| Legacy text output, 8 passages | 2,560 bytes | 2,560 bytes |
| JSON output, 8 passages, 8,192-byte budget | unavailable | 3,264 bytes |
| Existing/full suite | 14 passed | 16 passed |

The baseline used the same fixture and timing loop before the change. Times vary across runs and do not establish a performance difference. JSON carries extra structured metadata and is larger than the legacy text in this fixture. Bytes are an output-size proxy, not a token estimate or evidence of token savings. The new budget limits successful JSON output; it does not limit in-memory indexing.
