"""Second calculation, using exact symbolic linear systems (requires SymPy)."""
import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import sympy as sp


def main():
    root = Path(__file__).parent
    results = json.loads((root/"results.json").read_text())
    inputs = json.loads((root/"source_inputs.json").read_text())
    graph_edges = {"edge":[(0,1),(1,0)],"triangle":[(0,1),(0,2),(1,0),(1,2),(2,0),(2,1)],
                   "asymmetric_path":[(0,1),(1,0),(1,2),(2,1),(2,3),(3,2)],
                   "directed":[(0,1),(0,2),(1,2),(2,0)]}
    for case in results["reset_cases"]:
        edges = graph_edges[case["graph"]]
        n = max(max(edge) for edge in edges)+1
        A = sp.zeros(n)
        for i,j in edges:
            A[i,j] = 1
        P = sp.diag(*[1/sum(A.row(i)) for i in range(n)])*A
        g, r = sp.Rational(case["gamma"]), case["reset"]
        G = sp.zeros(n)
        G[:,r] = sp.ones(n,1)*g
        Q1 = (1-g)*P + G
        G[r,r] = 0
        Q2 = (1-g)*P + G
        weights = (1-g)*sp.eye(n)
        weights[r,r] = 1
        Q3 = weights*P + G
        if [[str(sum(M.row(i))) for M in (Q1,Q2,Q3)] for i in range(n)] != case["rows"]:
            raise ArithmeticError(case)
    for case in results["complete_graphs"]:
        n = case["n"]
        p = (sp.ones(n)-sp.eye(n))/(n-1)
        means = []
        for target in range(n):
            keep = [i for i in range(n) if i != target]
            q = p.extract(keep,keep)
            hitting = (sp.eye(n-1)-q).inv()*sp.ones(n-1,1)
            means.append(sum(hitting)/(n-1))
        if (str(sum(means)/n),str(sum(means))) != (case["target_mean"],case["printed_sum"]):
            raise ArithmeticError(case)
    for row, result in zip(inputs["table_rows"],results["table_checks"]):
        name, directed, n, links, _, _ = row
        degree = Decimal(links)*(1 if directed else 2)/n
        density = Decimal(links)/(Decimal(n)*(n-1)/(1 if directed else 2))
        deg = str(degree.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
        den = str(density.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))
        if (name,deg,den) != (result["network"],result["degree_display"],result["density_display"]):
            raise ArithmeticError(name)
    print("Exact matrix row sums: 48 cases. Absorbing-chain target means: 5 graphs. Decimal table checks: 6 rows. All agree.")


if __name__ == "__main__":
    main()
