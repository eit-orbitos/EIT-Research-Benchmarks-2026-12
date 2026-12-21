"""Optional NumPy replay of the field bootstrap and assignment sign-flip tests."""
import numpy as np
from score_pairs import evaluate
q=evaluate('predictions.csv','truth.csv')
rows=[q['pairs'][g]['methods']for g in sorted(q['pairs'],key=int)]
n=len(rows)
def vec(method,metric):return np.array([v[method][metric]for v in rows])
ix=np.random.default_rng(11138).integers(0,n,(20000,n))
def interval(d):return np.percentile(d[ix].mean(1),[2.5,97.5])
d=vec('R10','abs_sep_error_arcsec')-vec('R11','abs_sep_error_arcsec')
print('Mean reduction in absolute separation error, arcsec',d.mean(),'95% CI',interval(d))
print('Lower R11 separation errors',sum(d>0),'ties',sum(d==0))
loo=(d.sum()-d)/(n-1)
print('Range omitting one field',loo.min(),loo.max())
sign=2*np.random.default_rng(11137).integers(0,2,size=(99999,n))-1
for m in ['R11','R10']:
    t=vec(m,'swap_gain_arcsec')
    print(m,'assignment gain',t.mean(),'95% CI',interval(t),'p',(1+sum((t*sign).mean(1)>=t.mean()))/100000)
for m in ['R10','mean']:
    gain=vec(m,'assigned_arcsec')-vec('R11','assigned_arcsec')
    print('R11 position gain over',m,gain.mean(),'95% CI',interval(gain))
