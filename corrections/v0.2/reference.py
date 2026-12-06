"""Portable reference calculations. All energies and probabilities use exact fractions."""
import json
import sys
from fractions import Fraction
from pathlib import Path


def overlap(train_by_head, evaluation_ids):
    evaluation = set(evaluation_ids)
    shared = [set(rows) & evaluation for rows in train_by_head]
    return {"per_head": [len(ids) for ids in shared],
            "distinct_shared_ids": sorted(set().union(*shared))}


def routed_overlap(case):
    ids = case["row_ids"]
    count = case["reserve"]
    if any(type(row_id) is not int for row_id in ids) or len(set(ids)) != len(ids):
        raise ValueError("Row IDs must be unique integers")
    if type(count) is not int or not 0 < count < len(ids):
        raise ValueError("Require unique integer row IDs and a non-empty training and evaluation split.")
    evaluation = ids[-count:]
    if case["variant"] == "reserved":
        pool = ids[:-count]
    elif case["variant"] == "full_pool":
        pool = ids
    else:
        raise ValueError("Unknown sampling pool")
    # Draws are explicit integer positions in the selected pool.
    draws = case["draw_positions"]
    if any(type(i) is not int or not 0 <= i < len(pool) for positions in draws for i in positions):
        raise ValueError("Draw positions must be integer offsets within the sampling pool")
    heads = [[pool[i] for i in positions] for positions in draws]
    return dict(pool_size=len(pool), **overlap(heads, evaluation))


def lattice_energies(case):
    rows, cols = case["shape"]
    n, y = case["n"], case["y"]
    if rows <= 0 or cols <= 0 or len(n) != rows*cols or len(y) != len(n):
        raise ValueError("Open grid and array dimensions disagree")
    unary = Fraction(case["lambda_u"])
    pair = Fraction(case["lambda_p"])
    # Each bond is counted once; each missing neighbour is fixed to zero.
    degrees = [0]*len(n)
    smooth = 0
    cross = 0
    for r in range(rows):
        for c in range(cols):
            i = r*cols + c
            neighbours = []
            if c+1 < cols:
                neighbours.append(i+1)
            if r+1 < rows:
                neighbours.append(i+cols)
            for j in neighbours:
                degrees[i] += 1
                degrees[j] += 1
                smooth += (n[i] - n[j])**2
                cross += n[i]*n[j]
    padding = sum((4-d)*v*v for d,v in zip(degrees,n))
    padded = unary*sum((a-b)**2 for a,b in zip(n,y)) + pair*(smooth+padding)
    shift = unary*sum(b*b for b in y)
    on_site = 2*(unary + 4*pair)
    diagonal = sum(on_site*v*(v-1)/2 - (2*unary*b-on_site/2)*v for v,b in zip(n,y)) - 2*pair*cross
    return padded, shift, diagonal


def energy(case):
    padded, shift, diagonal = lattice_energies(case)
    threshold = Fraction(case["threshold"])
    return {"padded": str(padded), "constant": str(shift), "hamiltonian": str(diagonal),
            "hamiltonian_at_or_above": diagonal >= threshold}


def gap(case):
    before = lattice_energies(dict(case, n=case["before"]))
    after = lattice_energies(dict(case, n=case["after"]))
    if sum(case["before"]) != sum(case["after"]):
        raise ValueError("The gap case must preserve particle number")
    return {"padded_difference": str(after[0]-before[0]),
            "hamiltonian_difference": str(after[2]-before[2])}


def policy(case):
    weights = [Fraction(v) for v in case["weights"]]
    if not weights or min(weights) <= 0:
        raise ValueError("Exponentiated scores must be positive")
    total = sum(weights)
    # np.argmax in the archived code selects the first maximum.
    winner = weights.index(max(weights))
    return {"soft": [str(x/total) for x in weights], "hard_index": winner}


def predict(dataset):
    outputs = {}
    for case in dataset["cases"]:
        kind = case["task"]
        if kind == "overlap":
            value = overlap(case["train_by_head"],case["evaluation_ids"])
        else:
            value = {"route":routed_overlap, "energy":energy, "gap":gap, "policy":policy}[kind](case)
        if case["id"] in outputs:
            raise ValueError("Duplicate case ID")
        outputs[case["id"]] = value
    return outputs

if __name__ == "__main__":
    print(json.dumps(predict(json.loads(Path(sys.argv[1]).read_text())),indent=2,sort_keys=True))
