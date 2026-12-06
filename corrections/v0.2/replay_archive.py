"""Check upstream routing before and after applying the shipped patch in a scratch tree."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent
SOURCE = '3387307f676f38ee057c66d4a746a57bd4b769b582df819ea7d5f1326954c573'
PREVIOUS = 'fca25e31c67b88b4cc9a674d2f0ee592a129cc44bcb218b60219e69e30b9c85f'


def verify(path, expected):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f"SHA-256 mismatch for {path.name}")


def replay(source, previous):
    verify(source,SOURCE)
    verify(previous,PREVIOUS)
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp)
        with zipfile.ZipFile(previous) as bundle:
            for name in ['audit.py','fix_split.py']:
                (root/name).write_bytes(bundle.read('uncertainty/'+name))
            archived=json.loads(bundle.read('uncertainty/results.json'))
        sys.path.insert(0,str(root))
        from audit import capture
        prefix='decision_studies/rlhf/'
        relative=[prefix+'rlhf_real.py',prefix+'rlhf_real_v2.py']
        with zipfile.ZipFile(source) as z:
            for s in relative:
                (name,)=[n for n in z.namelist() if n.endswith('/'+s)]
                target=root/s
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(z.read(name))
                verify(target,archived['source_file_sha256'][s])
        def measure():
            real,gold=[(root/s).read_bytes() for s in relative]
            return {k:capture(real,src,k) for k,src in [('proxy',real),('gold',gold)]}
        original=measure()
        if original != archived['original']:
            raise ValueError("Original row replay differs from v0.1")
        for flags in [['--check'],[]]:
            subprocess.run(['git','apply',*flags,str(ROOT/'reward_holdout.patch')],cwd=root,check=True)
        patched=measure()
        if patched != archived['split_before_bootstrap']:
            raise ValueError("Patched row replay differs from the v0.1 corrected oracle")
        digests={s:hashlib.sha256((root/s).read_bytes()).hexdigest() for s in relative}
        return dict(source_sha256=SOURCE,previous_sha256=PREVIOUS,patched_file_sha256=digests,
                    original=original,patched=patched)


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('upstream_zip',type=Path)
    p.add_argument('benchmark_v01_zip',type=Path)
    args=p.parse_args()
    print(json.dumps(replay(args.upstream_zip,args.benchmark_v01_zip),indent=2,sort_keys=True))
