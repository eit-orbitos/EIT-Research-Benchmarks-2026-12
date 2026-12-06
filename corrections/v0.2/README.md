# Reward-model validation and Bose–Hubbard energy corrections

EIT Networks LLC · Development benchmarks v0.2 · 6 December 2026

This packet supplies two executable corrections, 22 scored examples, a separate answer key and reproducible reference outputs. It also tests the distinction between stochastic softmax selection and deterministic maximum-score selection. The cases have known outcomes. The suite can evaluate a research program that exports its answers in the format below.

## Findings and use

| Concern | Correction or check | Evidence |
| --- | --- | --- |
| Reward-head validation | Reserve the last 400 preference pairs before bootstrapping. The proxy script trains on the earlier rows. In the second script, the gold pool excludes the reserved tail and remains disjoint from the proxy pool. | The physical patch was applied to a fresh tree containing the two pinned upstream modules. On the archived configuration, shared evaluation IDs per head fell from 194–244 to 0 in 120 proxy heads and from 212–239 to 0 in eight gold heads. |
| Absolute energy | Use the diagonal Hamiltonian H = E_D − C(y), where C(y) is the unary weight times the sum of squared observations. The LaTeX replacement is in energy_identity.tex. | The occupation-basis Hamiltonian was compared with an independent four-neighbour sum. All 6,561 ternary 2 × 2 pairs and 4,096 binary 2 × 3 pairs agreed. For fixed observations the constant cancels from energy differences and preserves minimizers. |
| Selection and shift invariance | Label Fig. 5a–b as soft selection and Fig. 5c as maximum proxy reward over the candidate pool. T6 concerns a common shift of all logits. An empirical direction that is nearly uniform can affect selection. | Five examples cover weighted selection, common rescaling, unequal and tied scores. Weights (1, 2) give probabilities (1/3, 2/3); the hard rule always selects the second candidate. |

The overlap replay uses numeric pair IDs and a recording model in place of fitting. It does not estimate corrected accuracy or detect duplicate preference content under different row IDs. Measuring corrected accuracy requires a fresh model run on the reserved examples. The archived scripts require a CUDA environment, the preference dataset and model weights. The location and size of any change in reported accuracy remain open.

## Run and score

Python 3.12 or newer. The reference implementation and grader use the standard library.

```sh
python reference.py inputs.json > predictions.json
python score.py predictions.json
python verify_controls.py
sha256sum -c SHA256SUMS
```

To grade K2, Paper 4 or another system, supply inputs.json to the system or its own adapter. Write one output object keyed by case ID. Pass that file to score.py. Record the actual producer, revision, input and output digests, command and exit code. The expected.json file belongs on the scoring side. This release includes it for development and reproducibility. A self-replay is a reference result.

| Task | Inputs | Required output |
| --- | --- | --- |
| overlap | Lists of fitted row IDs per head and evaluation IDs | Unique shared count per head in input order, and sorted union of shared IDs. Repeated bootstrap draws count once per head. |
| route | Ordered unique integer row IDs, reserved tail length, variant and draw positions | Training pool size and the same overlap fields. Draw positions are zero-based in the selected pool. full_pool preserves the tail in the sampling frame; reserved removes it first. |
| energy | Open rectangular grid, row-major observation y and occupation n, exact unary/pair weights and threshold | Padded objective, observation constant, Hamiltonian and the boolean H ≥ threshold. Missing neighbours have occupation zero; the bulk coordination is four. |
| gap | Same grid and y, before/after configurations with equal particle number | Exact differences in the direction after minus before. |
| policy | Positive rational weights proportional to exp(score/temperature) | Normalized probabilities and zero-based index of the first maximum. A common multiplier represents a common logit shift. |

Use reduced fraction strings (e.g. "0", "-1/5") for energies and probabilities, integers for IDs and counts, and JSON booleans for threshold decisions. Field names and a complete example for each task are in expected.json. The grader requires one exact typed result per registered ID, accepts ID/key reordering and rejects additional or missing cases. Exit 0 means a complete match, exit 1 a scored discrepancy and exit 2 invalid input. It verifies the fixed inputs and answer-key digests in fixture_pins.sha256.

## Source-level replay and patch

The original author files are identifiable by SHA-256. Download the original [Zenodo v1.0.0 archive](https://doi.org/10.5281/zenodo.22904515) and the [EIT v0.1 benchmark ZIP](https://github.com/eit-orbitos/EIT-Research-Benchmarks-2026-12/blob/23b9bd7fcd0a83eb3c832e6ced85f7336350cce0/downloads/EIT_Research_Benchmarks_2026_12_v0.1.zip). Run the following with Git and NumPy 2.3.5 available.

```sh
python replay_archive.py /path/to/upstream.zip /path/to/EIT-v0.1.zip > replay.json
```

The runner verifies both archives and the original modules, uses the published v0.1 recording harness, applies reward_holdout.patch via git apply inside a fresh temporary tree, and replays both patched entry points to the point of scoring. source_replay.json contains the per-head counts and the SHA-256 of each patched module. To apply the same patch to your own clean upstream v1.0.0 checkout, run git apply --check followed by git apply with the absolute path to reward_holdout.patch. Use a fresh embedding cache for a new model experiment.

## Verification and interpretation

reference_score.json records 22 of 22 matches. control_results.json records 11 scorer checks, including reordering, deliberately wrong scientific values, duplicate/missing/extra IDs and malformed JSON. verify_controls.py also compares the independent real-space energy sum with the two energy expressions over 10,657 input pairs.

The EIT Evidence Adapter v0.2.4 inspected the pinned inputs.json. Its receipt records an integrity match and documentary inspection only. Its source revision is [5da9aa6](https://github.com/eit-orbitos/EIT-Evidence-Adapter/blob/5da9aa681c3e104a3f4bac219d42f06629892962/evidence_adapter.py). K2 Core and Paper 4 have no recorded native output for these 22 examples. The interface provided here is the portable benchmark contract. Native product qualification and independent blind evaluation are separate activities.

The source studies are [Nartallo-Kaluarachchi et al.](https://doi.org/10.1038/s42256-026-01340-7) and [Middleton, version 1](https://arxiv.org/abs/2612.04400v1). Prepared for EIT Networks LLC with ChatGPT assistance. First-party software uses [PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/), and first-party documentation uses [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). The patch contains context from the authors’ MIT-licensed software; see UPSTREAM_MIT_LICENSE.txt.
