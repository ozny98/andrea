"""Synthetic retrieval proxy: run `python3 benchmarks/retrieval.py`."""
import contextlib
import io
import json
from pathlib import Path
import statistics
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))
import andrea

rows = {f"S-0001-p0001-{i:08x}": {
    "id": f"S-0001-p0001-{i:08x}", "source": "S-0001",
    "path": "1-Materials/fixture.txt", "page": 1,
    "text": f"Fractions equivalent values lesson {i}. " + " ".join(["example"] * 35),
} for i in range(1000)}
times = []
for _ in range(20):
    start = time.perf_counter()
    hits = andrea.search(None, "fractions", 8, rows)
    times.append((time.perf_counter() - start) * 1000)
legacy = "".join(f"{h['id']}\n  {h['snippet']}\n  cite: {andrea.cite(h)}\n" for h in hits)
with contextlib.redirect_stdout(io.StringIO()) as out:
    andrea.emit_passages(hits, "snippet", 8192, True)
encoded = out.getvalue()
print(f"1000 synthetic passages, 20 searches, median {statistics.median(times):.3f} ms")
print(f"legacy text: {len(legacy.encode('utf-8'))} bytes, {len(hits)} passages")
print(f"JSON (8192-byte budget): {len(encoded.encode('utf-8'))} bytes, "
      f"{len(json.loads(encoded)['passages'])} passages")
