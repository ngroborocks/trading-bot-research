"""T25 regression tests for module_01b (audit C2 / H11).

Run: venv\Scripts\python.exe tests\test_module_01b_cache_device.py   (no pytest needed)
  1. the FinBERT score cache path must not depend on the current working directory
  2. the transformers pipeline must be given an explicit device (never auto-pick cuda:0 = the 5090)
Neither test loads the model.
"""
import os
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import modules.strategies.long_term.module_01b_edgar_finbert as m01b  # noqa: E402


def test_cache_path_is_cwd_independent():
    old_cwd = os.getcwd()
    with tempfile.TemporaryDirectory() as tmp:
        try:
            os.chdir(tmp)
            p = Path(m01b._get_cache_path("GE")).resolve()
        finally:
            os.chdir(old_cwd)
    assert p.is_absolute(), p
    assert REPO in p.parents, f"cache path {p} is outside the repo (CWD-relative?)"
    assert p.name == "GE_finbert.parquet"


def test_pipeline_gets_explicit_device():
    captured = {}

    def fake_pipeline(*args, **kwargs):
        captured.update(kwargs)
        return object()

    orig_pipe, orig_cache = m01b.pipeline, m01b._finbert
    try:
        m01b.pipeline, m01b._finbert = fake_pipeline, None
        m01b._get_finbert_pipeline()
    finally:
        m01b.pipeline, m01b._finbert = orig_pipe, orig_cache
    assert "device" in captured, "pipeline() called without device= (would auto-select cuda:0)"


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print(f"PASS {name}")
