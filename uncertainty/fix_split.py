"""Apply the benchmark's proposed validation split to an extracted v1.0.0 checkout."""
import hashlib
from pathlib import Path
import sys

def corrected_source(source, version):
    if version == 'proxy':
        old = 'heads = train_rm_ensemble(e_ch, e_rj, M, seed0=seed)'
        new = 'heads = train_rm_ensemble(e_ch[:-400], e_rj[:-400], M, seed0=seed)'
    elif version == 'gold':
        old = 'gold_heads = train_rm_ensemble(e_ch[half:], e_rj[half:], 8, seed0=9000)'
        new = 'gold_heads = train_rm_ensemble(e_ch[half:-400], e_rj[half:-400], 8, seed0=9000)'
    else:
        raise ValueError(version)
    guard = "if len(e_ch) <= 800:\n        raise ValueError('Need more than 800 preference pairs for the reserved evaluation split')\n    "
    key = 'e_ch_te = embed_texts(ch[-400:], "chosen_te"); e_rj_te = embed_texts(rj[-400:], "rejected_te")'
    if source.count(old)!=1 or source.count(key)!=1:
        raise ValueError("Unexpected source version")
    return source.replace(old, guard+new).replace(key, 'e_ch_te, e_rj_te = e_ch[-400:], e_rj[-400:]')

if __name__ == '__main__':
    import json
    pins=json.loads(Path(__file__).with_name('results.json').read_text())['source_file_sha256']
    root=Path(sys.argv[1])
    for variant,name in [('proxy','rlhf_real.py'),('gold','rlhf_real_v2.py')]:
        rel='decision_studies/rlhf/'+name
        raw=(root/rel).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=pins[rel]:
            raise ValueError("Source pin mismatch: "+rel)
    for variant,name in [('proxy','rlhf_real.py'),('gold','rlhf_real_v2.py')]:
        file=root/'decision_studies/rlhf'/name
        file.write_text(corrected_source(file.read_text(),variant))
