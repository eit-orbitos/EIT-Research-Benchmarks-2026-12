# EIT Hubble R13-VERIFY02 — ALT26
Toni Mladenovski (ORCID 0009-0009-8343-662X), EIT Networks LLC · 22 December 2026 · v1.0.0

This benchmark compares 11 frozen methods on 52 held-out Hubble Source Catalog targets in 26 previously used image groups. Each group has four reference anchors. These are catalog-coordinate forecasts, not future observations. Results do not establish generalization to new fields.

R10_A13_FULL37 ranked first in mean position error (113.639 arcsec). HYBRID ranked tenth (134.150 arcsec). HYBRID reproduced R11 separation by design (73.376 arcsec mean absolute error). Its 16 assignment wins in 26 fields give a two-sided binomial p of 0.32694. Predictive superiority was not established.

## Reproduce
Check SHA256SUMS.txt before running. Open Benchmark.html offline or run python code/score_verify02.py in a writable copy with Python 3.12, NumPy and SciPy. It scores fixed inputs and writes results in the extracted directory. Compare MODEL_RANKING.csv and the two ALL_* tables with the release originals. The public scorer adjusts paths and creates the logs directory. Forecasts are unchanged.

Independent Python verification passed 73/73 cases including 72 negative controls. The native K2 and Paper 4 G3 engines did not execute this Hubble task. The timestamp files preserve the pre-release state and bind digests to the recorded times. They cannot exclude earlier catalog access. The original frozen predictions SHA-256 is 38f9b8a798d5b42186e99e2827f0a352dddd9b2e8ca24794c67fd63029aa2c98.

## Attribution
Source measurements from MAST HSC v3 Summary MagAper2 and HCV retain their original terms. See https://archive.stsci.edu/ and the retrieval URLs in truth/TRUTH_52.csv. No NASA or STScI endorsement is implied. EIT Networks LLC documentation uses CC BY-NC-SA 4.0 (https://creativecommons.org/licenses/by-nc-sa/4.0/). EIT software and viewer use PolyForm Noncommercial 1.0.0 (https://polyformproject.org/licenses/noncommercial/1.0.0/).

[Download ALT26.zip](ALT26.zip) · [SHA-256](ALT26.zip.sha256)

[Zenodo record](https://zenodo.org/records/25535965) · DOI [10.5281/zenodo.25535965](https://doi.org/10.5281/zenodo.25535965) · [Toni Mladenovski on ORCID](https://orcid.org/0009-0009-8343-662X)
