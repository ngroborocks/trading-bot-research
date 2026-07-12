# Venue Targets (W3.3)

**Date compiled:** 2026-06-26. **Deadlines re-verified (T20):** 2026-07-12 — see the refresh block
directly below (source URLs attached; unverifiable items flagged HUMAN-VERIFY).
**Author context:** high-school junior, independent
researcher. **Paper:** ~13,832-word honest quantitative-finance study. Main results
are largely **negative/null** (marketed edges — ML/LLM sentiment, multi-source news,
high-frequency data, autonomous LLM agents — do **not** beat simple baselines), plus
a **methodological contribution** (one-engine fair comparison; a transaction-cost
"frequency wall"; 1/N equal-weight robustness that generalizes out-of-sample) and a
process contribution (an **LLM-adversarial-review** loop).

> **Update (Session 16):** the project has since grown to ~80 findings (F01–F72 + F80) with added
> rigor (pre-registration before OOS, multiple-comparison correction) and a live Alpaca *paper*
> deployment of the champion stack — all reinforcing the negative result. The venue assessment
> below is unchanged; these extensions (in `paper/supplements/`) only strengthen the pitch.

## T20 deadline refresh — web-verified 2026-07-12 (source URLs)

Re-checked the actionable/time-sensitive facts against live pages (July 2026). **All confirmed for
the current cycle:**

| Item | Verified value | Source (verified 2026-07-12) |
|---|---|---|
| ICAIF '26 paper deadline | **Aug 2, 2026** — Milan Nov 14–17; ≤8-page ACM `sigconf` incl. refs; CMT; double-blind | https://icaif2026.org/call-for-papers.html |
| Regeneron STS 2027 deadline | **Nov 5, 2026, 8:00pm ET** — apps open Jun 1–Nov 5, 2026; **seniors only** | https://www.societyforscience.org/regeneron-sts/ |
| arXiv endorsement (q-fin) | **Jan 21, 2026 policy:** institutional email alone **no longer sufficient**; new authors need academic email **+ prior authorship**, else a **personal endorsement** from an established arXiv author | https://blog.arxiv.org/2026/01/21/attention-authors-updated-endorsement-policy/ |
| PLOS ONE APC + null-results | **$2,477** (2026); **explicitly welcomes negative/null results**; partial fee assistance case-by-case | https://plos.org/fees/ |
| MDPI JRFM APC | **CHF 1,600** | https://www.mdpi.com/journal/jrfm/apc |
| SSRN (first move) | Free; **no endorser/affiliation**; light editorial screen (not peer review) | https://www.ssrn.com/ (prior-verified, stable) |

**Still HUMAN-VERIFY** (could not be confirmed for the 2026 cycle from a primary source this pass —
do NOT rely on these without checking):
- **ICAIF '26 *workshop* CFP** (separate from the main track) — not posted/found; watch `icaif2026.org`.
- Whether a **NeurIPS/ICML 2026 ML-finance workshop** runs + its paper deadline — workshop slate not finalized.
- **AAAI-27 Undergraduate Consortium** exact deadline + whether high-schoolers are eligible (extrapolated from AAAI-26; UC is undergrad-oriented).
- **Alt high-school journals** (JSR / IJHSR / STEM Fellowship) current scope + fees.
- **PLOS ONE partial-waiver** exact terms/amount for an unfunded independent author.
- **The author's grade→STS cycle:** STS 2027 (Nov 5, 2026) applies **only if Neil is a senior in fall 2026** — human must confirm grade.

This document assesses realistic venues honestly. Verification status is marked per
fact: **[verified-web]** = confirmed via a 2026 web lookup during compilation;
**[approximate]** = typical timing/requirement from prior cycles, not confirmed for
the current cycle — **verify before relying on it.**

A blunt framing note up front: two things about this paper cut against most academic
venues regardless of quality — (1) the headline results are negative, which raises the
bar for "why publish," and (2) sole high-school authorship with no institutional
affiliation or faculty co-author is unusual and, at some venues, a practical barrier
(arXiv endorsement, ISEF affiliated-fair gatekeeping). Neither is fatal, but both
should shape sequencing. The paper's genuine strengths — methodological honesty, a
clean fair-comparison design, and the adversarial-review process — are exactly the
things that travel well to **preprints, methods-friendly open-access journals, and
science-competition judging**, and travel poorly to **selective ML conference main
tracks**.

---

## 1. ML / Finance Workshops & Conferences

### 1.1 ACM ICAIF (Intl. Conference on AI in Finance)
- **What it is:** The main ACM venue dedicated to AI in finance. ICAIF '26 is the 7th
  edition, in **Milan, Nov 14–17, 2026**. Peer-reviewed, archival, reputable in the
  AI-in-finance community.
- **Deadline:** Paper submission **August 2, 2026** **[verified-web]**.
- **Length/format:** Max **8 pages**, two-column ACM `sigconf`, **including figures
  and references**; over-length papers rejected without review. PDF via Microsoft CMT.
  LaTeX preferred. **[verified-web]**
- **Cost:** No submission fee, but acceptance requires **in-person presentation** by an
  author (registration + travel to Milan; pre-recorded videos not accepted). That
  travel/registration cost is the real barrier here. **[verified-web]** No student
  track or fee waiver is advertised in the CFP. **[verified-web]**
- **Fit: WEAK–MODERATE.** Honest read:
  - *Against:* Competitive archival main track; reviewers favor methodological novelty
    or a working edge. A primarily-negative-results paper is a hard sell on the main
    track. The hard 8-page limit means a ~13.8k-word paper must be cut by ~70%, losing
    most of its value (the breadth across modules is the point). In-person presentation
    in Milan is a significant logistical/financial ask for a high-schooler.
  - *For:* The *content* (LLM agents add no alpha; transaction-cost wall; fair-engine
    methodology) is squarely on-topic and genuinely interesting to this audience.
  - *Better route here:* watch for an **ICAIF workshop** (separate CFP, usually lighter
    review, shorter papers, sometimes non-archival) rather than the main track. Workshop
    CFPs for '26 were not yet posted at compile time **[approximate]** — check
    `icaif2026.org` for a "workshops" call. A workshop is a realistic target; the main
    track is aspirational.

### 1.2 NeurIPS / ICML finance & "ML4Finance"-type workshops
- **What they are:** Topical, mostly **non-archival** workshops co-located with a major
  ML conference (NeurIPS 2026: Dec, multiple cities incl. Sydney/Paris/Atlanta
  **[verified-web]**). Finance/ML workshops appear irregularly (e.g., past "Robust ML
  in Finance," "AI in Finance" workshops); whether a finance workshop runs at NeurIPS/
  ICML 2026 is **not yet confirmed** **[approximate]** — the workshop slate is decided
  after the call-for-workshops (NeurIPS 2026 workshop *proposals* were due **Jun 6,
  2026** **[verified-web]**; the accepted workshop list and their paper deadlines come
  later, typically **Aug–Sep** with camera-ready in **Oct** **[approximate]**).
- **Length/format:** Typically **4–8 pages**, workshop-specific template; often
  non-archival (you keep the right to submit the full version elsewhere). **[approximate]**
- **Cost:** No submission fee; **attendance/registration** if presenting (in-person or
  virtual depending on workshop). **[approximate]**
- **Fit: WEAK.** Honest read: workshops *do* welcome negative/early results and
  position-style methods work, which suits this paper. But these workshops draw a very
  strong ML crowd; acceptance is uncertain and the relevant workshop may not even run
  in 2026. There is also no high-school accommodation. Treat as opportunistic: if a
  2026 ML-finance workshop is announced with a fall deadline, a tightly-scoped extract
  (e.g., "LLM agents add no alpha on a fair engine" or "the transaction-cost frequency
  wall") is a plausible 4-page submission. Not a venue to build the plan around.

---

## 2. Undergraduate / Early-Career Venues

### 2.1 AAAI Undergraduate Consortium (UC)
- **What it is:** A mentoring/presentation program at the AAAI conference for students
  doing AI research, with a poster and senior-researcher mentoring. AAAI-27 is in
  **Montréal, Feb 16–23, 2027** **[verified-web]**.
- **Deadline:** AAAI-27 UC call not yet posted at compile time. By analogy to AAAI-26
  (full UC application **Oct 6, 2026, 11:59pm AoE**) **[verified-web for AAAI-26]**,
  expect an **early-October 2026** AAAI-27 UC deadline **[approximate]**.
- **Length/format:** Application package (typically a short **2-page research summary**
  + CV + recommendation letter + statement), not a full archival paper. **[approximate]**
- **Cost:** No submission fee; travel/registration if accepted (financial support is
  sometimes available for UC participants). **[approximate]**
- **Fit: WEAK (eligibility).** Honest read: the UC is explicitly for **undergraduate**
  students. A high-school junior is **likely ineligible** (this is the most common
  blocker). *Verify the exact eligibility wording for AAAI-27* — a few programs allow
  "current undergraduates or those about to enter," but high-schoolers are typically
  out. If by senior year the author is a matriculated undergraduate, this becomes a
  genuinely good fit (negative-results AI work is welcome here, and mentoring is the
  point). For now: **park it; revisit when eligible.**

### 2.2 Regional IEEE conferences / student paper venues
- **What they are:** Regional IEEE conferences (e.g., area "Sigcon"/student-track or
  IEEE-region student paper competitions) and similar local engineering conferences.
  Quality and selectivity vary widely.
- **Deadline / length / cost:** Highly venue-specific; typically **4–6 page** IEEE
  two-column papers, **registration fee** to present, deadlines spread across the year.
  **[approximate — must be checked per specific conference]**
- **Fit: WEAK.** Honest read: these are real but uneven; many are pay-to-present with
  thin review, and most have no high-school accommodation. Without a specific named
  conference with a confirmed open CFP and a finance/ML scope, this is too vague to
  recommend. **Not on the shortlist** unless a specific, reputable regional venue with
  an open call surfaces.

### 2.3 Journal of Emerging Investigators (JEI) and other high-school journals
- **What it is:** JEI is a well-known open-access, peer-reviewed journal for **middle/
  high-school** student research, founded by Harvard graduate students. Historically a
  natural home for high-school work. **[verified-web]**
- **IMPORTANT scope change — likely disqualifying:** As of **March 10, 2026**, JEI
  narrowed its scope to **hypothesis-driven research in the life sciences and
  experimental physical sciences**, and **explicitly no longer accepts**: *purely
  computer science, data mining, or projects based solely on publicly available
  datasets.* Its "Topics We Accept" page lists **computer science** under topics it does
  **NOT** accept, classifies **data mining / machine learning** as out-of-scope
  "discovery research," and limits scope to natural-sciences hypothesis testing.
  Quantitative finance is outside that scope. **[verified-web]**
- **Cost:** ~**$35–$49** submission fee; scholarships available; no separate publication
  fee. **[verified-web]**
- **Fit: WEAK / effectively NOT A FIT (post-March-2026).** Honest read: this is a
  **correction to the original plan premise** — JEI *used* to be a strong high-school
  route, but this paper is exactly what the new rules exclude (ML/data-mining over
  public market datasets, no wet-lab hypothesis test). Submitting would very likely be a
  desk reject on scope. **Do not target JEI.** Other high-school journals exist (e.g.,
  *STEM Fellowship Journal*, *Journal of Student Research*, *International Journal of
  High School Research*) **[approximate — scopes vary, several DO accept computational/
  social-science work]**; *Journal of Student Research (JSR)* in particular has a broad
  scope and an explicit high-school track and is the most plausible high-school-journal
  fallback **[approximate — verify current scope/fee]**. Treat the high-school-journal
  class as **MODERATE only via a broad-scope journal like JSR**, and **WEAK/no for JEI.**

---

## 3. Open-Access Journals (no affiliation gatekeeping)

### 3.1 PLOS ONE
- **What it is:** Large, reputable, peer-reviewed, fully open-access megajournal that
  judges on **methodological rigor, not novelty or impact**, and **explicitly welcomes
  negative/null/inconclusive results** (it has run dedicated null-results collections).
  **[verified-web]**
- **Deadline:** Rolling submission (no deadline). **[verified-web]**
- **Length/format:** No hard length limit; structured original-research format; rigorous
  methods/data-availability requirements. **[verified-web]**
- **Cost:** APC **~$2,477** (2026) **[verified-web]**. Fee waivers / reduced fees exist
  for authors without funding (PLOS has a needs-based waiver program) **[approximate —
  verify current waiver terms]**. The APC and waiver process are the main practical
  hurdle for an unfunded high-schooler.
- **Fit: MODERATE (the best "real journal" fit).** Honest read:
  - *For:* PLOS ONE is one of the very few reputable journals whose stated mission is to
    publish rigorous work **regardless of whether the result is positive** — i.e., it is
    structurally hospitable to exactly this paper's negative-results core. No length
    limit means the full ~13.8k-word study can be presented. No institutional
    affiliation is required; high-school authors have published there (often with a
    faculty co-author, which strengthens but is not strictly required).
  - *Against:* ~31% acceptance; reviewers will scrutinize methodology hard (data
    sources, look-ahead controls, statistical claims, reproducibility) — which this
    paper is well-positioned for, but it must survive real peer review. The APC is
    non-trivial; budget for a **waiver request**. Turnaround is months.
  - *Verdict:* the strongest journal target for the negative-results angle, contingent
    on (a) a waiver and (b) the methods section being airtight.

### 3.2 MDPI — *Journal of Risk and Financial Management* (JRFM) / *Mathematics*
- **What they are:** Open-access MDPI journals. **JRFM** is directly on-topic (risk,
  quantitative finance, backtesting, portfolio methods). *Mathematics* is broader and
  would only fit a math-flavored extract. Fast review is MDPI's selling point; MDPI's
  prestige is debated and some readers discount it. **[verified-web for JRFM existence/APC]**
- **Deadline:** Rolling; also frequent **Special Issues** with their own timelines
  (a topical Special Issue can be an easier, well-matched entry point). **[verified-web]**
- **Length/format:** No strict length limit; MDPI template; structured. **[approximate]**
- **Cost:** JRFM APC **CHF 1,600** (~US$1,800) **[verified-web]**. Discounts sometimes
  offered to invited/Special-Issue authors or via institutional vouchers (unlikely to
  apply here). **[approximate]**
- **Fit: MODERATE.** Honest read:
  - *For:* JRFM is **scope-perfect** — backtesting, transaction costs, portfolio
    allocation, and even ML-in-finance are core topics; negative/replication-style
    findings are acceptable; no affiliation gate; rolling deadline removes time pressure.
    A matching **Special Issue** (e.g., on financial ML, risk modeling, or portfolio
    methods) would be the smart entry.
  - *Against:* Reputational discount of MDPI in some academic circles; the APC; fast
    review can mean lighter scrutiny (a double-edged thing for a methods paper that
    *wants* to be stress-tested). Choose JRFM **over** PLOS ONE only if scope-match and
    cost (CHF 1,600 < $2,477) matter more than maximizing prestige and adversarial review.
  - *Verdict:* solid #2 journal option; cheaper than PLOS ONE, more on-topic, slightly
    less prestigious.

---

## 4. Preprint Servers (fast, low-barrier, citable — do this first)

### 4.1 arXiv (q-fin.PM / q-fin.TR / q-fin.ST)
- **What it is:** The standard STEM preprint server. Relevant categories: **q-fin.PM**
  (Portfolio Management), **q-fin.TR** (Trading & Market Microstructure), **q-fin.ST**
  (Statistical Finance). Confers a citable, time-stamped, indexed preprint.
- **Deadline:** None (rolling). **[verified-web]**
- **Length/format:** No hard limit; PDF, ideally LaTeX. The paper's existing LaTeX
  (`paper/latex/main.tex`) is well-suited.
- **Cost:** Free. **[verified-web]**
- **The catch — endorsement:** arXiv requires **endorsement** for a first-time submitter
  to a category. As of a **January 2026 policy update**, an institutional email alone is
  **no longer sufficient**; new authors generally need either prior arXiv authorship in
  that domain **or** a **personal endorsement from an established arXiv author in the
  same q-fin domain.** **[verified-web]** For an unaffiliated high-schooler this is the
  real obstacle — you must find an endorser (e.g., a professor, a known q-fin author, or
  a mentor who has published in q-fin) willing to endorse. Without an endorser, arXiv is
  blocked.
- **Fit: MODERATE (high value *if* endorsement is obtained; otherwise blocked).**
  Honest read: arXiv is the highest-credibility free preprint and the natural home for a
  q-fin methods paper, and it does not care that results are negative. But the
  endorsement requirement is a genuine gate for someone with no academic network. **Plan
  A: secure a q-fin endorser. Plan B if that fails: SSRN (below).**

### 4.2 SSRN (Social Science Research Network)
- **What it is:** Elsevier-run preprint/working-paper repository, strong in finance and
  economics; widely used for finance working papers. Citable, indexed, time-stamped.
- **Deadline:** None (rolling). **[verified-web]**
- **Length/format:** PDF; title page with authors/affiliations; abstract; AI-use
  disclosure if AI was used (relevant here — disclose the LLM-assisted analysis and the
  LLM-adversarial-review process). **[verified-web]**
- **Cost:** Free; only a **free SSRN account** required. **[verified-web]**
- **No endorsement required:** anyone with a free account can submit; **no institutional
  affiliation or endorser needed** (papers pass a light editorial screen, not peer
  review). **[verified-web]** "Affiliation" can be listed as "Independent Researcher."
- **Fit: STRONG (as a first move).** Honest read: SSRN is the **lowest-friction,
  zero-cost, no-gatekeeper** way to get a citable, dated, public version of the paper
  immediately — ideal for an unaffiliated high-schooler and fully indifferent to
  negative results. It carries less STEM prestige than arXiv and is **not peer review**,
  so it doesn't substitute for a journal — but it establishes priority and a shareable
  link (useful for competition applications and for approaching potential arXiv
  endorsers). **This is the single most realistic immediate action.**

---

## 5. High-School Science Competitions

### 5.1 Regeneron Science Talent Search (STS)
- **What it is:** The most prestigious US science competition for **high-school seniors**
  — individual, independent research; large scholarships. **[verified-web]**
- **Deadline:** STS **2027** application is open through **8:00pm ET, Thursday Nov 5,
  2026.** **[verified-web]**
- **Eligibility:** Students in their **last year (senior year)** of US secondary school
  (citizenship-flexible). Research from **any year of high school** counts. **Only
  independent, individual research** — which this is. **[verified-web]**
- **Length/format:** Application includes a **max 20-page** original research paper +
  essays + recommendations + transcript (+ optional test scores). **[verified-web]**
- **Cost:** Free to enter. **[verified-web]**
- **Fit: MODERATE–STRONG (best-aligned competition), with one timing caveat.**
  Honest read:
  - *For:* This is **purpose-built** for exactly this author and project type — solo,
    independent, year-spanning research by a high-schooler. STS judging explicitly values
    **scientific rigor, methodology, and the research process**, not just a flashy
    positive result; an honest negative-results study with a clean fair-comparison design
    and an adversarial-review process is a *genuinely strong* STS narrative (rigor and
    intellectual maturity are what wins). The 20-page paper limit is generous and fits a
    condensed version of this work.
  - *Caveat (timing/eligibility):* STS is for **seniors**. The author is a **junior**
    now (2026). They cannot enter STS until their **senior-year cycle** — i.e., the **STS
    2027 deadline (Nov 5, 2026)** only applies if the author is a **senior in fall 2026.**
    If the author is a junior in 2025–26 and a senior in 2026–27, the relevant entry is
    **STS 2027 (Nov 5, 2026)** — **verify the author's grade against the cycle.** If they
    are a junior in fall 2026, they target **STS 2028 (~Nov 2027)** **[approximate]**.
  - *Verdict:* the top competition target — line the paper up for the author's senior-year
    STS cycle.

### 5.2 Regeneron ISEF (International Science & Engineering Fair)
- **What it is:** The world's largest pre-college science competition (grades 9–12).
  Has finance/economics-relevant categories (e.g., a Mathematics, or Systems Software /
  "Embedded Systems," or a Behavioral & Social Sciences / Economics-adjacent category;
  computational finance typically routes to **Mathematics** or **Systems Software**).
  **[verified-web]**
- **Deadline:** No single central deadline — **you must first win the right to attend via
  an ISEF-affiliated regional/state fair**, each with its own (typically **fall–winter**)
  deadline; ISEF 2027 itself is in **spring 2027.** **[verified-web]**
- **Eligibility/format:** Grades 9–12, under age 20; **≤12 months of continuous
  research**, nothing older than 18 months before the fair; **independent work**; strict
  rules including: **generative AI may be a tool but may NOT be used to write the research
  plan, abstract, or poster, and all presented material must be in the student's own
  words.** **[verified-web]** This last rule matters: the paper used LLMs heavily (LLM
  agents *and* an LLM-adversarial-review process) — that is fine as a **studied object /
  tool**, but the **competition write-up and poster must be the student's own words**,
  and AI use must be disclosed/cited.
- **Cost:** Affiliated-fair entry usually free/low-cost; travel to ISEF if you qualify.
  **[approximate]**
- **Fit: MODERATE, gated by the affiliated-fair pipeline.** Honest read:
  - *For:* A high-schooler with rigorous independent research is exactly ISEF's
    population; judges reward methodology and process; negative results presented as a
    rigorous investigation can do well.
  - *Against:* You **cannot apply to ISEF directly** — you must enter and place at an
    affiliated fair first, which means committing to that regional pipeline and its
    earlier (fall) deadlines. The **12-month research-window** rule may be a constraint if
    this project spanned a long time. The **own-words / AI-authorship** rules require a
    clean, student-authored poster and paper. Achievable but logistically front-loaded.
  - *Verdict:* a strong *competition* avenue **if** the author is willing to go through a
    local affiliated fair; otherwise STS (no affiliated-fair requirement) is the simpler
    competition path.

### 5.3 International equivalents (brief)
- Examples: **Regeneron ISEF** already is the international fair. National/international
  analogues include country-specific olympiads/fairs and programs like **EUCYS** (EU
  Contest for Young Scientists, for European students), the **Breakthrough Junior
  Challenge** (a 3-minute explainer video — different format, not a paper venue), and
  various national science fairs. **[approximate — eligibility is region-specific]**
- **Fit: WEAK–MODERATE, region-dependent.** Most require national affiliation/qualifying
  rounds. Only worth pursuing if the author is in (or eligible for) the relevant country
  pipeline. Not central to a US-based plan; STS + (optional) ISEF cover the high-value
  competition space.

---

## 6. Honest Cross-Cutting Notes

- **Negative results are an asset *only* at the right venues.** They are welcomed at
  **PLOS ONE**, tolerated/normal at **preprints (arXiv/SSRN)** and **JRFM**, and
  *rewarded* in **competition judging that values rigor (STS, ISEF)** — but they are a
  liability at **selective ML main tracks (ICAIF main, NeurIPS/ICML)**, where novelty/
  positive performance dominate. Aim the negative-results framing at the first group.
- **High-school sole authorship** blocks or hampers: **arXiv** (needs an endorser),
  **AAAI UC** (undergrad-only), and **JEI** (now scope-excluded anyway). It is *fine* at:
  **SSRN, PLOS ONE, JRFM** (no affiliation gate) and is *the point* at **STS/ISEF.**
- **A faculty/mentor co-author or endorser** would materially open doors (arXiv
  endorsement; smoother PLOS ONE/JRFM review; stronger competition recommendation
  letters). Worth seeking even one supportive mentor.
- **AI-use disclosure** is required or expected almost everywhere now (SSRN explicitly;
  ISEF strictly; journals generally). Because this paper *studies* LLMs and *uses* an
  LLM-adversarial-review process, write a clear AI-use/methods disclosure once and reuse it.
- **Length mismatch:** ~13.8k words fits journals/preprints/competition papers (20-page
  STS, no-limit PLOS/JRFM/arXiv) but **must be heavily cut** for any 8-page conference/
  workshop — plan a separate condensed extract for those, don't try to shoehorn the whole
  paper in.

---

## 7. Recommended Shortlist (top 3–4) and Sequencing

**Shortlist (in priority order):**

1. **SSRN preprint** — *Fit: STRONG (first move).* Free, no endorser, no affiliation,
   indifferent to negative results, citable immediately. Do this **now** to establish a
   dated, shareable version.
2. **Regeneron Science Talent Search (STS)** — *Fit: MODERATE–STRONG.* Purpose-built for
   a solo high-school researcher; rewards rigor and process over positive results; 20-page
   paper; free. Target the author's **senior-year cycle** (STS 2027 deadline **Nov 5,
   2026** *if* the author is a senior in fall 2026 — verify grade/cycle).
3. **PLOS ONE** — *Fit: MODERATE (best real-journal fit).* The leading reputable journal
   that explicitly publishes rigorous **negative/null** results, no length limit, no
   affiliation gate. Apply for an **APC waiver**. This is the peer-reviewed credential.
4. **(Alternative/parallel) MDPI *JRFM*** — *Fit: MODERATE.* Scope-perfect for
   backtesting/transaction-cost/portfolio methods, rolling deadline, cheaper APC
   (CHF 1,600) — a good substitute or backup for PLOS ONE, esp. via a matching Special
   Issue. Use if PLOS ONE stalls or its APC waiver is denied.

**Realistic sequencing:**

- **Step 1 (now):** Post to **SSRN** as "Independent Researcher." Verify success: a live,
  citable SSRN URL + DOI/abstract page. This costs nothing and unblocks everything else
  (shareable link for competition apps and for soliciting an arXiv endorser).
- **Step 2 (in parallel, optional):** Seek an **arXiv q-fin endorser** (a q-fin-published
  professor/mentor). If obtained, cross-post to **arXiv (q-fin.PM/TR/ST)** for higher
  STEM visibility. Verify: accepted arXiv listing. If no endorser materializes, skip —
  SSRN already covers the preprint need.
- **Step 3 (fall, senior-year cycle):** Prepare and submit to **Regeneron STS** for the
  author's senior year (verify the correct cycle/deadline against the author's grade).
  Verify: complete application submitted before the Nov deadline. *(Optionally also enter
  an ISEF-affiliated fair if willing to run that pipeline — note own-words/AI rules.)*
- **Step 4 (rolling, for the peer-reviewed credential):** Submit the full paper to
  **PLOS ONE** (with APC-waiver request), or to **MDPI JRFM** if scope/cost/Special-Issue
  match better. Verify: editorial decision through peer review. Prepare a **condensed
  8-page extract** *only if* an **ICAIF or ML-finance workshop** call with a fall deadline
  appears — treat that as opportunistic, not core.

**Venues explicitly de-prioritized (with honest reasons):** JEI (now scope-excludes
ML/data-mining/public-dataset work as of Mar 2026); AAAI Undergraduate Consortium
(undergrad-only — revisit if/when the author matriculates); ICAIF main track and
NeurIPS/ICML main tracks (selective, novelty-driven, hostile to negative results, hard
8-page limit, in-person cost); generic regional IEEE conferences (too vague / pay-to-
present without a specific reputable open call).

---

### Verification log (what was/wasn't confirmed for the current cycle)
- **[verified-web]** ICAIF '26 deadline (Aug 2, 2026), 8-page limit, in-person rule;
  STS 2027 deadline (Nov 5, 2026) + eligibility + 20-page limit; ISEF eligibility/
  affiliated-fair/AI rules; JEI March-2026 scope narrowing & exclusions + fee; PLOS ONE
  APC ($2,477) + negative-results policy; JRFM APC (CHF 1,600); SSRN free/no-endorsement;
  arXiv endorsement requirement + Jan-2026 policy update; AAAI-27 dates; NeurIPS-2026
  workshop-proposal deadline (Jun 6, 2026).
- **[approximate / verify]** AAAI-27 UC exact deadline & eligibility (extrapolated from
  AAAI-26); existence/timing of a NeurIPS/ICML 2026 finance workshop and ICAIF '26
  workshop CFP; alternative high-school journals' (JSR etc.) current scope/fees; regional
  IEEE specifics; international-competition eligibility; PLOS-ONE waiver terms; the
  author's exact grade-to-STS-cycle mapping (depends on whether they are a senior in
  fall 2026).
