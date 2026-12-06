"""Discrete holding-time checks for arXiv:2508.06961v2; Python standard library."""
from fractions import Fraction as F
import json


def evaluate(masses):
    # masses[t-1] = probability of first departure at age t.
    law = [F(p) for p in masses]
    if any(p < 0 for p in law) or sum(law) != 1 or law[-1] == 0:
        raise ValueError("Supply a finite exit law with positive terminal mass.")
    survival = [sum(law[age:]) for age in range(len(law))]
    hazards = [p/s for p,s in zip(law,survival)]
    exits = [s*h for s,h in zip(survival,hazards)]
    direct_mean = sum(t*p for t,p in enumerate(law,1))
    tail_mean = sum(survival)
    if direct_mean != tail_mean or sum(exits) != 1 or exits != law:
        raise ArithmeticError("full-support identities")
    result = {
        "exit_law": law, "survival_ages_0_through_T_minus_1": survival,
        "truncated_eq5": sum(exits[:-1]),
        "eq4_first_line_per_unit_arrival_mass": sum(s*p for s,p in zip(survival[:-1],exits[:-1])),
        "eq4_second_line_per_unit_arrival_mass": sum(exits[:-1]),
        "full_exit_mass": sum(exits), "direct_mean": direct_mean, "tail_mean": tail_mean,
        "printed_eq6": sum(t*s for t,s in enumerate(survival))
    }
    return {k:[str(x) for x in v] if isinstance(v,list) else str(v) for k,v in result.items()}


def main():
    cases=[evaluate(p) for p in ([1],[0,1],[0,0,1],[F(1,2),F(1,2)],
                                 [F(1,2),F(1,4),F(1,4)],[F(1,4),F(1,4),F(1,2)])]
    witness=cases[4]
    expected={"truncated_eq5":"3/4","eq4_first_line_per_unit_arrival_mass":"5/8",
              "eq4_second_line_per_unit_arrival_mass":"3/4","direct_mean":"7/4","printed_eq6":"1"}
    if any(witness[k]!=v for k,v in expected.items()):
        raise ArithmeticError("three-age witness")
    print(json.dumps(cases,indent=2))


if __name__ == "__main__":
    main()
