# December 2026 research benchmarks: reward-model validation and Bose–Hubbard energy offsets

Version 0.1, 6 December 2026. EIT Networks LLC. Prepared with ChatGPT assistance.

## Reproduce the results

1. Download the original software ZIP from [Zenodo record 22904515](https://doi.org/10.5281/zenodo.22904515). Its SHA-256 is `3387307f676f38ee057c66d4a746a57bd4b769b582df819ea7d5f1326954c573`.
2. With Python 3.12 and NumPy 2.3.5, run `python uncertainty/audit.py /path/to/upstream.zip`. Compare stdout with `uncertainty/results.json`. The instrumented replay traces row selection before training. It uses numeric identifiers and a recording model. The proposed patch in `uncertainty/fix_split.py` can also be applied to a disposable copy of the pinned upstream tree. No corrected empirical accuracy is asserted.
3. Run `python bose_hubbard/audit.py`. Compare stdout with `bose_hubbard/results.json`. This standalone standard-library check uses exact rational arithmetic on an open 2 × 2 lattice.
4. Run `python screening/yang_mills.py` to reproduce the SU(2) local-dimension and qubit-count positive control.
5. Use `sha256sum -c SHA256SUMS` from the unpacked release root to verify every listed payload.

## Scope and sources

The two technical notes document an evaluation split used for the reported 0.67 accuracy and a fixed-data additive offset in Eq. (12) of a preprint. The separate Yang–Mills control reproduces local dimensions and the qubit count. This release contains development cases with known outcomes. No K2 Core, Paper 4 evaluator, CUDA model training or Lean qualification run is represented.

- [Nartallo-Kaluarachchi et al., publisher article](https://doi.org/10.1038/s42256-026-01340-7) and [upstream software release](https://doi.org/10.5281/zenodo.22904515).
- [Middleton, arXiv:2612.04400v1](https://arxiv.org/abs/2612.04400v1).
- [Jha et al., arXiv:2612.04479v1](https://arxiv.org/abs/2612.04479v1). Source PDF SHA-256: 0102e848d356ec2103e89aea338d24f81192e3a666b7a8f7541516dbf918051e.

## Licences

EIT-authored software is licensed under [PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/). EIT documentation is licensed under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). The upstream software identified in the audit is MIT-licensed. Its source rights remain with the original authors.
