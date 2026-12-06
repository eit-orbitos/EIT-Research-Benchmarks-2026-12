# Exact finite-graph checks for random-walk resetting, target means and network statistics
EIT-RW-CHECKS-01, version 0.1 | 6 December 2026 | EIT Networks LLC

This development benchmark contains four known-outcome checks. The arithmetic concerns stated definitions and printed values. The scope of each finding and questions for the authors are given in the technical notes.

1. Zelenkovski et al., [Entropy 25, 293](https://doi.org/10.3390/e25020293), §2.1, equations (1) and (2). With a common Γ diagonal and G[r,r]=0, the row of the reset node sums to 1−γ. Both the component rule in (1) and disabling reset while taking an ordinary step at r preserve unit row mass. This distinction can affect hitting times.
2. Mirchev et al., [arXiv:2411.08608v1](https://arxiv.org/pdf/2411.08608v1), equations (7)–(8). The printed sum differs by a factor N from the described target mean. The [related 2023 chapter](https://doi.org/10.1007/978-3-031-28276-8_2) has separate version status. The normalization in the publisher's chapter and figure-generating code is unverified.
3. The same public manuscript, Table 1. Under standard simple-graph definitions, five of six mean-degree entries and two of six densities differ at the displayed precision under nearest rounding. One density discrepancy (FB-Pages) is compatible with truncation. The Euroroad row is a matching control. Component and edge-count conventions could help explain the others.

## Reproduce
From the extracted package root, run:

    python3 audit.py > replay.json
    cmp replay.json results.json
    sha256sum -c SHA256SUMS

The main runner uses only Python's standard library. A separate matrix-based calculation uses SymPy 1.14.0:

    python3 crosscheck.py

All 48 reset configurations (152 rows), five complete graphs and six table rows were checked by both implementations. Source file fingerprints refer to UTF-8 HTML extractions. The distributed source_inputs.json fixes the transcribed formulae and inputs; it is included in SHA256SUMS. The public package contains original notes and software. This is a known-answer development case. Neither K2 Core nor the Paper 4 evaluator was run on it. No independent personnel review or reproduction of the articles' figures is claimed.

Prepared with ChatGPT assistance for Toni Mladenovski, EIT Networks LLC. The authors of the source papers are cited as such. EIT software: [PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/). EIT documentation: [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).

## Finite holding times
A fourth benchmark checks Basnarkov's [arXiv:2508.06961v2](https://arxiv.org/pdf/2508.06961v2), equations (4)–(7), related to [the journal article](https://doi.org/10.1016/j.chaos.2025.117578). On the exit law (1/2, 1/4, 1/4), the two printed lines of (4) give 5/8 and 3/4 per unit arrival mass; including the terminal departure with conditional hazards gives 1. Equation (6) gives 1 step, whereas the direct mean and survival sum both give 7/4. Run the six laws with:

    python3 sojourn.py > sojourn_replay.json
    cmp sojourn_replay.json sojourn_results.json

The technical note asks for version-of-record and implementation clarification.
