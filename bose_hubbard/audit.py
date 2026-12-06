"""Evaluate the original zero-padded objective and the diagonal Hamiltonian exactly."""
from fractions import Fraction as Q
from itertools import product
import json

def run():
    unary, pair = Q(1), Q(1,5)
    edges = [(0,1),(0,2),(1,3),(2,3)]
    U, V = 2*(unary+4*pair), 2*pair
    states = list(product(range(3), repeat=4))
    total = zero = mismatches = 0
    for y in states:
        constant = unary*sum(t*t for t in y)
        for n in states:
            data = unary*sum((a-b)**2 for a,b in zip(n,y))
            smooth = pair*sum((n[i]-n[j])**2 for i,j in edges)
            padded = data+smooth+2*pair*sum(a*a for a in n)
            h = sum(U/2*a*(a-1) - (2*unary*b-U/2)*a for a,b in zip(n,y))
            h -= V*sum(n[i]*n[j] for i,j in edges)
            assert h+constant == padded
            total += 1
            zero += (constant==0)
            mismatches += (h!=padded)
            if y==(1,0,0,0) and n==y:
                witness=dict(y=y,n=n,N=sum(n),H=str(h),E_D=str(padded),C=str(constant))
    assert mismatches==6480 and zero==81
    return dict(grid=[2,2],labels=[0,1,2],comparisons=total,
                printed_equality_mismatches=mismatches,zero_offset_controls=zero,
                corrected_identity_matches=total,fixed_particle_witness=witness)
if __name__=='__main__':
    print(json.dumps(run(),indent=2,sort_keys=True))
