"""Verify the fixed answer key, test the scorer, and check the energy identity independently."""
import copy
import itertools
import json
from fractions import Fraction as Q
from pathlib import Path
import subprocess
import sys
import tempfile

from reference import lattice_energies, predict
from score import ROOT, read_json


def scorer_controls(temp):
    baseline = predict(read_json(ROOT/'inputs.json'))
    def test(pred, exit_code, matches=None, raw=False):
        path = temp/'submission.json'
        path.write_text(pred if raw else json.dumps(pred))
        p = subprocess.run([sys.executable,str(ROOT/'score.py'),str(path)],capture_output=True,text=True)
        if p.returncode != exit_code:
            raise ValueError(f"Unexpected scorer exit {p.returncode}: {p.stderr}")
        if matches is not None and json.loads(p.stdout)['matched'] != matches:
            raise ValueError("Unexpected number of matches")
    tests={}
    def check(name, predictions, code, matches=None, raw=False):
        test(predictions,code,matches,raw)
        tests[name]=dict(expected_exit=code,observed_exit=code)
    n=len(baseline)
    check('reference',baseline,0,n)
    check('reordered_ids',dict(reversed(list(baseline.items()))),0,n)
    for label,case,field,value in [
        ('false_disjoint','DRU-02','per_head',[0,0,0]),
        ('unshifted_energy','BHM-01','hamiltonian','4/5'),
        ('threshold_equality','BHM-02','hamiltonian_at_or_above',False),
        ('hard_as_soft','POL-01','soft',['0','1']),
        ('boolean_as_integer','BHM-01','hamiltonian_at_or_above',0),
    ]:
        altered=copy.deepcopy(baseline)
        altered[case][field]=value
        check(label,altered,1,n-1)
    missing=baseline.copy()
    del missing['DRU-01']
    check('missing_case',missing,1,n-1)
    check('extra_case',dict(baseline,UNREGISTERED={}),1,n)
    check('duplicate_id','{"DRU-01":{},"DRU-01":{}}',2,raw=True)
    check('malformed','{',2,raw=True)
    return tests


def independent_padded(n,y,rows,cols):
    # Interior bonds counted twice using a four-direction walk; exterior bonds counted once.
    edge_sum = 0
    boundary_sum = 0
    for r in range(rows):
        for c in range(cols):
            val=n[r*cols+c]
            for dr,dc in [(-1,0),(1,0),(0,-1),(0,1)]:
                rr,cc=r+dr,c+dc
                if 0<=rr<rows and 0<=cc<cols:
                    edge_sum+=(val-n[rr*cols+cc])**2
                else:
                    boundary_sum+=val**2
    return sum((v-b)**2 for v,b in zip(n,y)) + Q(edge_sum,10) + Q(boundary_sum,5)


def exhaustive_energy():
    counts={}
    for rows,cols,labels in [(2,2,3),(2,3,2)]:
        states=list(itertools.product(range(labels),repeat=rows*cols))
        mismatches=0
        for y in states:
            offset=sum(b*b for b in y)
            for n in states:
                full=independent_padded(n,y,rows,cols)
                ed,c,h=lattice_energies(dict(shape=[rows,cols],n=n,y=y,lambda_u='1',lambda_p='1/5'))
                if (ed,c,h)!=(full,offset,full-offset):
                    raise ValueError(f'Energy discrepancy at {n}, {y}')
                mismatches+=h!=full
        counts[f'{rows}x{cols}']={'comparisons':len(states)**2,'unshifted_mismatches':mismatches}
    return counts


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        controls=scorer_controls(Path(tmp))
    print(json.dumps(dict(scorer=controls,energy=exhaustive_energy()),indent=2))
