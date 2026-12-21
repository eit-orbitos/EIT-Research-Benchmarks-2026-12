"""Rebuild the R11 forecast from the four anchors and frozen R10 directions."""
from pathlib import Path
import math, csv, hashlib, statistics
from itertools import combinations
from score_pairs import evaluate
def load(name):
    with open(name,encoding='utf8',newline='')as f:return list(csv.DictReader(f))
def check(cond,msg):
    if not cond:raise ValueError(msg)
def add(a,b):return tuple(i+j for i,j in zip(a,b))
def scale(t,a):return tuple(t*i for i in a)
def norm(v):return math.hypot(*v)
def unit(v):return scale(1/norm(v),v)
def sky(ra,de):
    a=math.radians(float(ra));b=math.radians(float(de))
    return math.cos(a)*math.cos(b),math.sin(a)*math.cos(b),math.sin(b)
def ang(x,y):return 2*math.atan2(norm(add(x,scale(-1,y))),norm(add(x,y)))
def log(c,p):
    q=add(p,scale(-sum(i*j for i,j in zip(c,p)),c))
    return scale(ang(c,p),unit(q))
def exp(c,v):
    t=norm(v)
    return add(scale(math.cos(t),c),scale(math.sin(t)/t if t else 1,v))
def predict(anchors,p1,p2):
    c=unit(tuple(map(sum,zip(*anchors))))
    goal=statistics.median(ang(i,j)for i,j in combinations(anchors,2))
    radius=max(ang(c,a)for a in anchors)
    a,b=log(c,p1),log(c,p2)
    m=scale(.5,add(a,b));v=unit(add(a,scale(-1,b)))
    def pair(t):return [exp(c,add(m,scale(s*t,v)))for s in [1,-1]]
    lo=0.;hi=2*radius
    check(0<goal<=ang(*pair(hi)) and norm(m)+hi<.1,'bracketing')
    for _ in range(55):
        mid=(lo+hi)/2
        if ang(*pair(mid))<goal:lo=mid
        else:hi=mid
    return c,pair((lo+hi)/2)
def main():
    pred=load('predictions.csv');ref=load('anchors.csv')
    check(hashlib.sha256(Path('predictions.csv').read_bytes()).hexdigest()=='ed1bb0dcd6a7e2d590ad2ea3bc7b3ca8694a8ce57cb24455184fc3cdc89c7bee','forecast digest')
    check(hashlib.sha256(Path('PROTOCOL.md').read_bytes()).hexdigest()=='61cfba5dd88c6d1b9bbe7745acb27fb35136839a6a52b1d769cc1ae22b3432c5','protocol digest')
    check(len(pred)==56 and len(ref)==112 and len({r['target']for r in pred}|{r['MatchID']for r in ref})==168,'ID counts')
    errors=[]
    for a,b in zip(pred[::2],pred[1::2]):
        A=[sky(x['MatchRA'],x['MatchDec'])for x in ref if x['GroupID']==a['GroupID']]
        check(len(A)==4 and a['GroupID']==b['GroupID'],'anchors')
        c,p=predict(A,*[sky(t['RA_R10_deg'],t['Dec_R10_deg'])for t in (a,b)])
        for y,t in zip(p,[a,b]):
            errors.append(math.degrees(ang(y,sky(t['RA_R11_deg'],t['Dec_R11_deg'])))*3600)
            check(ang(c,sky(t['RA_mean_deg'],t['Dec_mean_deg']))<1.e-10,'mean')
    check(max(errors)<1.e-6,'R11 reconstruction')
    q=evaluate('predictions.csv','truth.csv')
    for name,w,err,sep in [('R11',15,122.68366,104.57217),('R10',16,114.1802,138.68021),('mean',0,112.6092,169.93230)]:
        m=q['methods'][name]
        check(m['correct']==w and abs(m['mean_arcsec']-err)<.0001 and abs(m['mean_abs_sep_error_arcsec']-sep)<.0001,name)
    print('PASS. 56 R11 directions reconstructed, maximum difference %.3g arcsec.'%max(errors))
    print('PASS. 28 paired comparisons for R11, R10 and the reference mean.')
if __name__=='__main__':main()
