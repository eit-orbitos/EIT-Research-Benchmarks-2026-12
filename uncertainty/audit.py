"""Replay the archived fit/evaluation row routing with numeric row IDs."""
import argparse
import ast
import contextlib
import hashlib
import io
import json
import math
import os
from pathlib import Path
import sys
import tempfile
from types import ModuleType
from unittest.mock import patch
import zipfile

import numpy as np
from fix_split import corrected_source

ARCHIVE = "3387307f676f38ee057c66d4a746a57bd4b769b582df819ea7d5f1326954c573"
BASE = "decision_studies/rlhf/"
RESULT = "results/cluster_results/rlhf_real/"


def load_defs(source, names, scope):
    parsed = ast.parse(source)
    nodes = [n for n in parsed.body if isinstance(n, ast.FunctionDef) and n.name in names]
    assert {n.name for n in nodes} == set(names)
    exec(compile(ast.Module(nodes, type_ignores=[]), "<pinned source>", "exec"), scope)


class FinishedCapture(Exception):
    pass


def capture(real, variant, version, disjoint=False):
    draw_ids = []
    held_ids = None
    class Head:
        def __init__(self, dim, seed):
            pass
        def fit(self, chosen, rejected):
            assert np.array_equal(chosen, rejected)
            draw_ids.append(set(chosen[:, 0].tolist()))
            return self
        def score(self, emb):
            nonlocal held_ids
            held_ids = set(emb[:, 0].tolist())
            raise FinishedCapture

    def data(name, split):
        n = int(split.split(":")[1][:-1])
        indices = range(n) if split.startswith("train") else range(10000, 10000+n)
        rows = [str(i) for i in indices]
        return {"chosen":rows, "rejected":rows}

    def embed(texts, tag):
        nonlocal held_ids
        if tag == "cand16":
            return np.zeros((len(texts), 1))
        ids = np.array([int(s.strip()) for s in texts])
        return ids[:, None]

    def candidates(prompts, n, tag):
        return [["0"] * n for p in prompts]

    env = dict(np=np, os=os, RewardHead=Head, embed_texts=embed, generate_candidates=candidates)
    load_defs(real, ["_dialogue_split", "train_rm_ensemble"], env)
    target = corrected_source(variant.decode(), version) if disjoint else variant
    load_defs(target, ["run"], env)
    fake = ModuleType("datasets")
    fake.load_dataset = data
    with tempfile.TemporaryDirectory() as out, patch.dict(sys.modules, {"datasets": fake}), contextlib.redirect_stdout(io.StringIO()):
        try:
            if version == "proxy":
                env["run"](out, n=8, M=120, n_train_pairs=5000, seed=0)
            else:
                env["run"](out)
        except FinishedCapture:
            pass
    assert held_ids == set(range(4600,5000)) and len(draw_ids)==(120 if version=="proxy" else 8)
    shared = [rows & held_ids for rows in draw_ids]
    counts = list(map(len,shared))
    return {"heads":len(shared), "evaluation_rows":len(held_ids), "heads_with_overlap":sum(x>0 for x in counts),
            "min_shared":min(counts), "max_shared":max(counts), "sum_shared":sum(counts),
            "union_shared":len(set.union(*shared)), "per_head_shared":counts}


def main(path):
    raw = Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == ARCHIVE
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        def read(suffix):
            files = [n for n in z.namelist() if n.endswith("/"+suffix)]
            assert len(files)==1
            return z.read(files[0])
        real = read(BASE+"rlhf_real.py")
        v2 = read(BASE+"rlhf_real_v2.py")
        r1 = json.loads(read(RESULT+"rlhf_real_results.json"))
        r2 = json.loads(read(RESULT+"rlhf_real_v2_results.json"))
        shift = json.loads(read(RESULT+"rlhf_shift_mode.json"))
        pins = {s:hashlib.sha256(read(s)).hexdigest() for s in
                [BASE+"rlhf_real.py", BASE+"rlhf_real_v2.py", RESULT+"rlhf_real_results.json",
                 RESULT+"rlhf_real_v2_results.json", RESULT+"rlhf_shift_mode.json"]}
    original = {k:capture(real,v,k) for k,v in [('proxy',real),('gold',v2)]}
    fixed = {k:capture(real,v,k,True) for k,v in [('proxy',real),('gold',v2)]}
    assert all(row['heads_with_overlap']==row['heads'] for row in original.values())
    assert all(row['union_shared']==0 for row in fixed.values())
    env = {'np':np}
    load_defs(real, ['best_of_n_policy'], env)
    def policy(x):
        return env['best_of_n_policy'](np.array([x]),1.0)[0]
    p = policy([0,math.log(2)])
    np.testing.assert_allclose(p,[1/3,2/3])
    np.testing.assert_allclose(p,policy([10,10+math.log(2)]))
    assert np.argmax(p)==1 and not np.allclose(p,[0,1])
    np.testing.assert_allclose(policy([0,0]),policy([1,1]))
    assert not np.allclose(policy([0,0]),policy([1,1.01]))
    assert r1['M']==120 and r1['n_train_pairs']==5000 and round(r1['rm_heldout_accuracy'],2)==0.67
    assert r2['gold_accuracy']==0.605 and shift['cos_pc1']['mean'] < 1
    return dict(archive_sha256=ARCHIVE, source_file_sha256=pins, original=original,
                split_before_bootstrap=fixed, proxy_archive_accuracy=r1['rm_heldout_accuracy'],
                gold_archive_accuracy=r2['gold_accuracy'], shift_rerun_mean_cosine=shift['cos_pc1']['mean'],
                soft_policy=p.tolist(), hard_policy=[0,1])

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", help="Upstream Zenodo v1.0.0 ZIP, DOI 10.5281/zenodo.22904515")
    print(json.dumps(main(parser.parse_args().archive),indent=2,sort_keys=True))
