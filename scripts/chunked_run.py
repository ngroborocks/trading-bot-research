"""
chunked_run.py (T14) — kill-timer-safe resumable runner.

The agent environment kills long jobs at ~3 min. This runs a list of items through a
`process()` function in TIME-BOUNDED chunks, persisting per-item results to a JSON state file,
so a killed-and-restarted run resumes exactly where it stopped and never re-does completed work.

`process(item)` MUST be deterministic for the resume to be behaviour-preserving — the ordered
result list is then identical to a single uninterrupted pass over the same items.

    from scripts.chunked_run import chunked_run
    done, results = chunked_run(items, process, "results/state.json", chunk_seconds=150)
    # re-invoke the *process* until done is True; `results` (when done) is aligned to `items`.

Self-test:  venv\\Scripts\\python scripts/chunked_run.py --demo   (simulates repeated kills)
"""
import json
import sys
import time
from pathlib import Path


def chunked_run(items, process, state_path, chunk_seconds=150):
    """Process `items` resumably in <= chunk_seconds slices. Returns (all_done, ordered|None).

    State persists to `state_path` as {"n", "results": {idx: value}} after each chunk. Re-invoke
    (a fresh process) until all_done. `ordered` is the full result list only when all_done.
    """
    state_path = Path(state_path)
    done = {}
    if state_path.exists():
        try:
            done = json.loads(state_path.read_text()).get("results", {})
        except Exception:
            done = {}

    n = len(items)
    start = time.time()
    progressed = False
    for idx in range(n):
        k = str(idx)
        if k in done:
            continue
        done[k] = process(items[idx])
        progressed = True
        if time.time() - start >= chunk_seconds:
            break

    if progressed or not state_path.exists():
        state_path.parent.mkdir(parents=True, exist_ok=True)
        state_path.write_text(json.dumps({"n": n, "results": done}))

    all_done = len(done) == n
    ordered = [done[str(i)] for i in range(n)] if all_done else None
    return all_done, ordered


def run_to_completion(items, process, state_path, chunk_seconds=150):
    """Convenience: loop chunked_run within ONE process until done, returning the ordered list.
    (Cross-process kill-safety still comes from the persisted state on each chunk.)"""
    while True:
        done, ordered = chunked_run(items, process, state_path, chunk_seconds=chunk_seconds)
        if done:
            return ordered


def _demo():
    """Simulate repeated ~kills: tiny chunk_seconds so it takes many process-like slices, then
    assert the resumed output equals a single-pass reference. Also proves state persistence."""
    state = Path("results/_chunked_run_demo_state.json")
    state.unlink(missing_ok=True)
    items = list(range(20))
    calls = {"n": 0}

    def process(x):
        calls["n"] += 1
        time.sleep(0.02)
        return x * x

    # Drive it in tiny time slices, re-invoking chunked_run like separate processes would.
    slices = 0
    while True:
        slices += 1
        done, ordered = chunked_run(items, process, state, chunk_seconds=0.05)
        if done:
            break
        if slices > 500:
            raise RuntimeError("demo did not converge")

    reference = [x * x for x in range(20)]
    ok = (ordered == reference) and (calls["n"] == 20)  # each item processed exactly once
    print(f"chunked_run demo: {slices} chunk-slices, {calls['n']} process calls (expected 20), "
          f"resumed result {'== reference' if ordered == reference else '!= reference'}")

    # prove resume skips completed work: another call does zero new process() calls
    before = calls["n"]
    chunked_run(items, process, state, chunk_seconds=1.0)
    no_rework = (calls["n"] == before)
    print(f"re-run after completion made {calls['n'] - before} new process calls (expected 0) -> "
          f"{'no rework' if no_rework else 'REWORK BUG'}")
    state.unlink(missing_ok=True)

    ok = ok and no_rework
    print("RESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    if "--demo" in sys.argv:
        sys.exit(_demo())
    print(__doc__)
