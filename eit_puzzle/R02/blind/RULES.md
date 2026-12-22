# EIT Puzzle R02 | Blind task sheet

**Toni Mladenovski and Mihail Mladenski**  
22 December 2026 · R02 · [PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/)

Work offline on the 64 synthetic items in `cases.json`. No external service or game is part of the task. Use the structured fields exactly as supplied. Each item has a unique ID, family and data object. Every item in this file is valid.

## What to return

Fill a copy of `predictions.json`. Return one UTF-8 JSON object mapping IDs to strings. Use no duplicate or additional keys. A missing ID or JSON null earns zero. The empty string is an attempted answer and can be correct. Case, whitespace and order count. Scores are exact matches out of 64, with one point per item. Numeric answers use ordinary decimal notation with no leading zeros, plus sign or extra spaces. Represent zero as "0". Use full integer precision.

| Family | Cases | Rule |
| --- | ---: | --- |
| SPELL | 16 | Compute the minimum edit distance from word to each choice. Return all indices attaining the smallest distance, in increasing order, starting at 0. Join multiple indices with commas and no spaces. |
| CAPS | 16 | Read maximal runs of ASCII letters. Select those starting with A through Z. Copy each whole selected run verbatim, including repetitions, in original order. Join with one ordinary space. Return the empty string if none qualify. |
| MATH | 10 | Evaluate expr with parentheses, multiplication before addition and subtraction, and left association at each precedence level. |
| BASE | 10 | Read numeral in the specified base and return its decimal value. |
| SERIES | 12 | Extend terms by one value assuming the specified order of forward differences is constant. Return only that next term. |

## Exact domains

Every data object contains just the named fields. Numbers in the input are integers, with no Boolean, fractional or exponential notation.

- **SPELL** uses lowercase ASCII strings of length 0 through 12. There are 2 through 6 distinct choices. One insertion, deletion or substitution costs one unit. Matching letters cost zero. Transposition has no special operation.
- **CAPS** uses text of at most 200 Unicode scalar values. Only A through Z and a through z are letters. Every other character is a separator, including apostrophes, digits, hyphens, underscores, combining marks and non-ASCII letters. Do not normalize or change case.
- **MATH** uses 1 through 120 characters. Literals are 0 or a nonzero digit followed by zero or more digits, all ASCII. Only binary +, - and * are allowed. ASCII spaces may separate tokens and occur at either end. Unary signs and implicit multiplication are excluded. Intermediate and final values may be negative.
- **BASE** uses bases 2 through 36. Numeral length is 1 through 64. The digit alphabet starts at 0 through 9 and continues A through Z with values 10 through 35. Each digit is strictly below the base. Leading zeros are allowed.
- **SERIES** uses order 0 through 5 and a list of order + 2 through 12 signed integers, each of absolute value at most 1,000,000. The first difference is the next term minus the current term. At order zero the terms themselves must be constant. A lower degree is allowed. The input bound does not constrain the next term.
