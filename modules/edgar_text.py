"""
edgar_text.py — one place for "what text of an 8-K do the text models see".

Audit C1 / Finding 81: module_01b, train_module_01c.py and module_01c all fed the model the
FIRST 512 tokens (~2,048 chars) of each filing's primaryDocument, which is always the SEC cover
page ("UNITED STATES SECURITIES AND EXCHANGE COMMISSION … FORM 8-K …"). Every model therefore
scored/learned boilerplate, not the filing.

`filing_body(text)` returns the filing from its first Item heading ("Item 2.02 …", "Item 5. …")
onward, with HTML entities unescaped, so a 512-token window covers the substantive part
(median 8-K body ≈ 2.6k chars). If no Item heading is found the full (unescaped) text is
returned unchanged, so nothing is ever lost.
"""

import html
import re

_ITEM_HEADING = re.compile(r"\bItem\s+\d+(\.\d+)?\b", re.IGNORECASE)


def filing_body(text) -> str:
    """Text from the first 'Item N[.NN]' heading onward (HTML-unescaped); full text if none."""
    if not isinstance(text, str) or not text:
        return ""
    text = html.unescape(text)
    m = _ITEM_HEADING.search(text)
    return text[m.start():] if m else text
