# EIT Puzzle Benchmark R02

**[Toni Mladenovski](https://orcid.org/0009-0009-8343-662X) and Mihail Mladenski**  
Released 22 December 2026 · [PolyForm Noncommercial 1.0.0](LICENSE.md)

The benchmark measures exact answers on 64 offline synthetic tasks. It includes ties, empty responses, token boundaries, signed arithmetic, long numerals and finite differences. The original R02 task bank and scoring rules are unchanged. All tasks are independent of external games.

[Participant ZIP](Puzzle_R02_Blind.zip) · [Evaluation ZIP](Puzzle_R02_Evaluation.zip) · [SHA-256 checksums](Puzzle_R02.sha256)

## Choose the right archive

- **Puzzle_R02_Blind.zip** contains the task bank, the rules, a blank response template, attribution and the license. Give this archive alone to a participant.
- **Puzzle_R02_Evaluation.zip** contains both reference implementations, the controls, the verifier, the recorded receipt data and the file adapter. The code can reconstruct all answers. Keep it outside the participant's environment until the submission has been recorded.

Public availability makes prior exposure possible. For a controlled comparison, document access restrictions, the solver build, the invocation and the original response file. Never interpret the score as an unseen evaluation without evidence of isolation.

## Score or verify offline

Use Python 3.12 and Node.js 24 with their standard libraries. From the extracted evaluation directory run the commands below. Supply the participant's own file to the second command.

```sh
python3 -I -B verify.py
python3 -I -B verify.py --score ../predictions.json
python3 -I -B test_g3.py
```

The denominator is always 64. Each exact match earns one point. A missing entry or null counts as omitted. The empty string is a valid answer. The scorer rejects extra IDs, duplicate JSON keys and non-string answers other than null. See [the rules](blind/RULES.md) for all five families.

| Family | Count | Independent reference methods |
| --- | ---: | --- |
| SPELL | 16 | Prefix edit matrix and zero-one graph search |
| CAPS | 16 | Regular expressions and a Unicode scalar scan of ASCII runs |
| MATH | 10 | Restricted syntax tree and recursive descent over arbitrary-precision integers |
| BASE | 10 | Radix conversion and positional powers |
| SERIES | 12 | Difference tables and exact polynomial interpolation |

## Recorded validation

On 20 December 2026 the two reference implementations agreed on 64 of 64 cases. Both rejected all 30 malformed inputs. In a separate local run, K2 accepted 64 valid certificates and rejected all 160 single-coordinate mutations. Each of the 64 fresh-process replays returned the same receipt. These counts describe reference computations. No external candidate was scored.

The release verifier regenerates the LP documents, checks the exact integer inequalities and compares their digests with all 288 archived receipts. The receipts retain the original execution policy fields, including HOLD for run data. Their verification does not launch K2. The private runtime, raw operational logs and stored answer key are excluded. The exported file protocol is documented in [G3.md](G3.md). Native Paper 4 G3 execution and qualification remain unverified.

For SPELL, every prefix distance is bounded by its predecessor costs. The sum objective forces their jointly attainable maxima. For CAPS, character flags, a span mask and the encoded text record selection and order. The compiler converts raw input to equations before certificate verification. Multiplication uses the evaluated right operand as a fixed coefficient. These fixed-case checks cannot establish general solver accuracy.

## Citation and license

Toni Mladenovski and Mihail Mladenski (2026). *EIT Puzzle Benchmark R02*. Version R02. [GitHub release directory](https://github.com/eit-orbitos/EIT-Research-Benchmarks-2026-12/tree/main/eit_puzzle/R02).

The original materials in this R02 release are licensed under the [PolyForm Noncommercial License 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/). The full license is included in each archive. This release-specific notice applies to this directory only.
