"""Exact finite-graph checks. Run with Python 3.8+ using only the standard library."""
import json
from fractions import Fraction as F
from pathlib import Path


def reset_checks():
    graphs = {
        "edge": [[1], [0]],
        "triangle": [[1, 2], [0, 2], [0, 1]],
        "asymmetric_path": [[1], [0, 2], [1, 3], [2]],
        "directed": [[1, 2], [2], [0]],
    }
    cases = []
    for name, neighbors in graphs.items():
        n = len(neighbors)
        for reset in range(n):
            for gamma in (F(0), F(1,4), F(1,2), F(1)):
                row_totals = []
                for i, adj in enumerate(neighbors):
                    p = [F(int(j in adj), len(adj)) for j in range(n)]
                    eq1 = [(1-gamma)*p[j] + gamma*(j == reset) for j in range(n)]
                    eq2 = [(1-gamma)*p[j] + gamma*(j == reset and i != reset) for j in range(n)]
                    no_self_reset = p if i == reset else eq1
                    observed = [sum(eq1), sum(eq2), sum(no_self_reset)]
                    expected = [1, 1-gamma*int(i == reset), 1]
                    if observed != expected:
                        raise ArithmeticError((name, reset, gamma, i, observed, expected))
                    row_totals.append([str(value) for value in observed])
                cases.append(dict(graph=name, reset=reset, gamma=str(gamma), rows=row_totals))
    return cases


def complete_graph_checks():
    # For a uniform walk on K_n, every non-target state has a one-step
    # chance 1/(n-1) of hitting the target, regardless of the current state.
    cases = []
    for n in (2, 3, 4, 5, 7):
        success = F(1, n-1)
        mean_hit = 1 / success
        if mean_hit != 1 + (1-success)*mean_hit:
            raise ArithmeticError("first-step identity")
        by_target = [sum(mean_hit for a in range(n) if a != z)/(n-1) for z in range(n)]
        total = sum(by_target)
        mean = total/n
        if (mean,total) != (n-1,n*(n-1)):
            raise ArithmeticError("target aggregation")
        cases.append(dict(n=n, target_mean=str(mean), printed_sum=str(total)))
    return cases


def rounded(value, places):
    # All inputs in this audit are nonnegative. Round half up at display precision.
    scale = 10**places
    integer = (2*value.numerator*scale + value.denominator)//(2*value.denominator)
    return f"{integer//scale}.{integer%scale:0{places}d}"


def table_checks(rows):
    outputs = []
    for name, directed, n, links, printed_degree, printed_density in rows:
        degree = F(links if directed else 2*links,n)
        density = degree/(n-1)
        degree_display = rounded(degree,2)
        density_display = rounded(density,4)
        outputs.append(dict(network=name, degree_exact=str(degree), degree_display=degree_display,
                            degree_matches=degree_display == printed_degree,
                            density_exact=str(density), density_display=density_display,
                            density_matches=density_display == printed_density))
    if [x["network"] for x in outputs if x["degree_matches"]] != ["Euroroad"]:
        raise ArithmeticError("degree controls")
    if [x["network"] for x in outputs if not x["density_matches"]] != ["Wikipedia","FB-Pages"]:
        raise ArithmeticError("density controls")
    return outputs


def main():
    source = json.loads(Path(__file__).with_name("source_inputs.json").read_text())
    results = dict(reset_row_order=["equation_1","equation_2_literal","ordinary_step_at_reset"],
                   reset_cases=reset_checks(), complete_graphs=complete_graph_checks(),
                   table_checks=table_checks(source["table_rows"]))
    print(json.dumps(results,indent=2,ensure_ascii=False))


if __name__ == "__main__":
    main()
