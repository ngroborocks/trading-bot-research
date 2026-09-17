"""
paced_finbert.py -- compute-budgeted ("paced") FinBERT scorer for EDGAR 8-K filings.

Why this exists
---------------
module_01b feeds FinBERT only the first ~2048 characters of each filing (one 512-token
window).  For an 8-K that window is the SEC cover page ("UNITED STATES SECURITIES AND
EXCHANGE COMMISSION ... FORM 8-K ..."), so FinBERT answers "neutral" for every filing and
module_01b's cached scores are all exactly 0.0 -- the "ML" strategy never had a signal.

This scorer tokenises the WHOLE filing, splits it into 510-token windows and scores the
windows in document order up to a compute budget ("anytime" inference).  The budget is
expressed as a replay speed:

    windows_allowed = max(1, round(1 / speed))

so speed=1.0 reproduces the original one-window behaviour and speed=0.05 lets the model
run 20x longer per filing (20 windows -- the whole document for nearly every 8-K).
Wall-clock latency per filing is measured and returned so compute cost can be compared
with the real decision budget (one trading day for daily bars).

Score = mean over scored windows of P(positive) - P(negative), in [-1, 1].
legacy_score = module_01b's exact behaviour: the pipeline run on the RAW text[:2048]
(no HTML unescape, first 510 tokens), +/- top-label confidence, 0 when the top label is
neutral -- kept so the original zero-signal behaviour can be reproduced side by side.
latency_s covers the model forward passes only (tokenising the whole filing is excluded).
"""

import html
import time

import numpy as np
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer
from transformers.utils import logging as hf_logging

MODEL = "ProsusAI/finbert"
WINDOW = 510  # 512 minus [CLS] and [SEP]

hf_logging.set_verbosity_error()  # silence the "sequence length > 512" tokenizer warning


class PacedFinBERT:
    def __init__(self, device: str, calib_text: str):
        self.device = device
        self.tok = AutoTokenizer.from_pretrained(MODEL)
        self.model = AutoModelForSequenceClassification.from_pretrained(MODEL).to(device).eval()
        id2label = {int(k): v.lower() for k, v in self.model.config.id2label.items()}
        self.pos = next(i for i, n in id2label.items() if n == "positive")
        self.neg = next(i for i, n in id2label.items() if n == "negative")
        self.neu = next(i for i, n in id2label.items() if n == "neutral")
        self.window_latency_s = self._calibrate(calib_text)

    def windows(self, text: str) -> list:
        ids = self.tok(html.unescape(text or ""), add_special_tokens=False,
                       truncation=False)["input_ids"]
        return [ids[i:i + WINDOW] for i in range(0, len(ids), WINDOW)]

    @torch.no_grad()
    def _probs(self, window: list) -> list:
        ids = torch.tensor([[self.tok.cls_token_id] + window + [self.tok.sep_token_id]],
                           device=self.device)
        return torch.softmax(self.model(input_ids=ids).logits, dim=-1)[0].tolist()

    def _calibrate(self, text: str, n: int = 25) -> float:
        """Median wall-clock seconds for one 512-token forward pass (after warm-up)."""
        w = (self.windows(text) or [[self.tok.pad_token_id] * WINDOW])[0]
        times = []
        for _ in range(n):
            t0 = time.perf_counter()
            self._probs(w)
            times.append(time.perf_counter() - t0)
        return float(np.median(times[5:]))

    def score(self, text: str, speed: float) -> dict:
        allowed = max(1, int(round(1.0 / speed)))
        wins = self.windows(text)
        t0 = time.perf_counter()
        probs = [self._probs(w) for w in wins[:allowed]]
        latency = time.perf_counter() - t0
        if not probs:
            return dict(score=0.0, legacy_score=0.0, n_windows=0, n_total=0, latency_s=latency)
        p = np.array(probs)
        raw = self.tok((text or "")[:2048], add_special_tokens=False)["input_ids"][:WINDOW]
        p0 = self._probs(raw)
        top = int(np.argmax(p0))
        legacy = 0.0 if top == self.neu else (p0[top] if top == self.pos else -p0[top])
        return dict(
            score=float((p[:, self.pos] - p[:, self.neg]).mean()),
            legacy_score=float(legacy),
            n_windows=len(probs),
            n_total=len(wins),
            latency_s=latency,
        )
