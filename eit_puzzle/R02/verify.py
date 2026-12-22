"""Check the R02 public release offline. No native G3 or K2 invocation."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import argparse, json, subprocess, sys

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import eit_puzzle_r02 as bench
from certificates import compile_case, variants, arithmetic_ok

def need(ok,label):
    if not ok:
        raise ValueError(label)

def oracle(path):
    output=subprocess.run(['node',str(ROOT/'oracle.mjs'),str(path)],
                          check=True,capture_output=True,timeout=60)
    return json.loads(output.stdout,object_pairs_hook=bench.pairs)

def check_receipt(row,doc,positive,pin):
    digest=sha256((json.dumps(doc,sort_keys=True,separators=(',',':'))+'\n').encode()).hexdigest()
    rc=0 if positive else 1
    status='PASS' if positive else 'FAIL'
    check=dict(family='LP',scope='TASK',article_6c='ACTIVE',publication='HOLD',
               candidate_conformance_status='NOT_RUN',status=status)
    if positive:
        check.update(certificate_type='OPTIMAL',verifier_sha256=pin)
    else:
        check.update(reason='InvalidCertificate')
    expected=dict(mode='RUN',families=['LP'],scope='TASK',publication='HOLD',
                  candidate_conformance_status='NOT_RUN',reference_status='NOT_RUN',
                  input_sha256=digest,checks=[check],task_status=status)
    need(type(row['exit']) is int and row==dict(exit=rc,receipt=expected),'receipt mismatch')

def run(predictions=None):
    path=ROOT/'blind/cases.json'
    tasks=bench.read(path,bench.PIN)
    summary=bench.read(ROOT/'results.json')
    saved=bench.read(ROOT/'receipts.json')
    need([t['id'] for t in tasks]==bench.IDS and set(saved)==set(bench.IDS),'case ids')
    traces=bench.inspect(tasks)
    need(oracle(path)==traces,'independent comparison')
    key={i:t['answer'] for i,t in traces.items()}
    kb=(json.dumps(key,indent=2,sort_keys=True)+'\n').encode()
    need(sha256(kb).hexdigest()==bench.KEY_PIN,'reference digest')
    bad=ROOT/'controls/invalid.json'
    cases=bench.read(bad)
    need(len(cases)==30 and bench.inspect(cases)==oracle(bad)==
         {c['id']:{'error':'INVALID'} for c in cases},'invalid inputs')
    counts=Counter()
    for case in tasks:
        i=case['id']
        doc,idx=compile_case(case,traces[i])
        records=saved[i]
        seen=set()
        for name,witness in variants(doc,idx):
            positive=(name=='valid')
            need(arithmetic_ok(witness)==positive,'integer check '+i)
            check_receipt(records[name],witness,positive,summary['k2']['verifier_sha256'])
            counts[name]+=1
            seen.add(name)
        need(set(records)==seen|{'replay'} and records['valid']==records['replay'],'replay '+i)
        counts['replay']+=1
    need(dict(counts)==summary['k2']['passed_by_kind'] and sum(counts.values())==288,'tally')
    result=dict(reference_matches=len(key),invalid_rejected=len(cases),
                receipt_bindings=sum(counts.values()),witness_mutations=sum(counts.values())-2*len(key),
                fresh_K2_execution=False,native_G3_execution=False)
    if predictions is not None:
        result['candidate_score']=bench.score(bench.read(predictions),key)
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--score',type=Path,help='Candidate ID to string response JSON')
    print(json.dumps(run(parser.parse_args().score),indent=2,sort_keys=True))
