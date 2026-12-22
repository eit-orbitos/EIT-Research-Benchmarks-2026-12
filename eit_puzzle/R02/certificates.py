"""R02 exact LP compiler for the fixed, validated inputs. No answer key access.
For every row, A x <= b. Variables have no implicit sign constraint.
"""
import re
from math import comb
from copy import deepcopy

def require(condition, detail):
    if not condition:
        raise ValueError(detail)

class Model:
    """Acyclic upper bounds for the edit graph, equalities everywhere else."""
    def __init__(self):
        self.rows=[]  # (left variable, sign, constant, predecessors)
        self.x=[]
        self.active=[]
    def add(self,options,equality=False):
        k=len(self.x)
        v=[b+sum(w*self.x[j] for j,w in deps.items()) for b,deps in options]
        self.x.append(min(v))
        self.active.append((len(self.rows)+v.index(min(v)),equality))
        self.rows.extend((k,1,b,deps) for b,deps in options)
        if equality:
            require(len(options)==1,"one affine equality required")
            self.rows.append((k,-1,*options[0]))
        return k
    def eq(self,b,terms=None):
        return self.add([(b,terms or {})],True)
    def document(self):
        n=len(self.x)
        c=[1]*n
        mass=c.copy()
        y=[0]*len(self.rows)
        for k in range(n-1,-1,-1):
            i,eq=self.active[k]
            if mass[k]<0:
                require(eq,"negative weight on upper bound")
                i+=1
            y[i]=abs(mass[k])
            for j,a in self.rows[i][3].items():
                mass[j]+=a*mass[k]
        A,b=[],[]
        for k,sign,constant,deps in self.rows:
            row=['0']*n
            row[k]=str(sign)
            for j,a in deps.items():
                row[j]=str(-sign*a)
            A.append(row)
            b.append(str(sign*constant))
        return dict(schema_version="0.1",problem=dict(sense="max",A=A,b=b,c=list(map(str,c))),
                    certificate=dict(type="optimal",x=list(map(str,self.x)),y=list(map(str,y))))

def spell(z,d,trace):
    a=d['word']
    terminals=[]
    grids=[]
    for t in d['choices']:
        grid={}
        for i in range(len(a)+1):
            for j in range(len(t)+1):
                options=[]
                if i: options.append((1,{grid[i-1,j]:1}))
                if j: options.append((1,{grid[i,j-1]:1}))
                if i and j: options.append((int(a[i-1]!=t[j-1]),{grid[i-1,j-1]:1}))
                grid[i,j]=z.add(options or [(0,{})])
        terminals.append(grid[len(a),len(t)])
        grids.append([grid[0,0],len(a)+1,len(t)+1])
    best=z.add([(0,{j:1}) for j in terminals])
    costs=[z.x[j] for j in terminals]
    winners=[i for i,v in enumerate(costs) if v==z.x[best]]
    require(costs==trace['distances'] and ','.join(map(str,winners))==trace['answer'],"SPELL trace")
    # Prefer a losing terminal so the winner set is unchanged by the control.
    loser=next((i for i,v in enumerate(costs) if v>min(costs)),None)
    altered=terminals[loser] if loser is not None else best
    return dict(grids=grids,terminals=terminals,best=best,indices=winners,
                changes=[['x',altered,z.x[altered]+1,'losing_distance' if loser is not None else 'minimum'],
                         ['x',0,1,'grid_origin']])

def pack(s):
    v=0
    for ch in s:
        v=128*v+ord(ch)
    return v

def caps(z,d,trace):
    # A character transition, independent of the predictor's token regex.
    s=d['text']
    def letter(i):
        if not 0<=i<len(s): return False
        v=ord(s[i])
        return 65<=v<=90 or 97<=v<=122
    flags=[]
    spans=[]
    boundary={}
    for i,ch in enumerate(s):
        start=letter(i) and not letter(i-1)
        end=letter(i) and not letter(i+1)
        if not letter(i):
            k=z.eq(0)
        elif start:
            k=z.eq(int(65<=ord(ch)<=90))
        else:
            k=z.eq(0,{flags[-1]:1})
        flags.append(k)
        if start or end:
            boundary[k]=(int(start)+2*int(end))*4**i
        if start and z.x[k]: spans.append([i,None])
        if end and z.x[k]: spans[-1][1]=i+1
    # Little-endian base-4 boundary mask and a big-endian base-128 rendering.
    # Offsets for the latter are compiled from the selected spans.
    mask=z.eq(0,boundary)
    coeff={}
    place=1
    for idx in range(len(spans)-1,-1,-1):
        start,end=spans[idx]
        for i in range(end-1,start-1,-1):
            coeff[flags[i]]=place*ord(s[i])
            place*=128
        if idx:
            coeff[flags[start]]+=place*32
            place*=128
    output=z.eq(0,coeff)
    answer=trace['answer']
    labels=[s[i:j] for i,j in spans]
    require(spans==trace['spans'] and ' '.join(labels)==answer and pack(answer)==z.x[output],"CAPS trace")
    wrong=labels.copy()
    if len(set(labels))>=2:
        idx=next(i for i,v in enumerate(labels) if v!=labels[0])
        wrong[0],wrong[idx]=wrong[idx],wrong[0]
        mutation=pack(' '.join(wrong))
        typ='swap_tokens'
    else:
        mutation=pack(answer+'X')
        typ='append_character'
    return dict(flags=flags,mask=mask,render=output,spans=spans,
                changes=[['x',output,mutation,typ],['x',mask,z.x[mask]+1,'span_mask']])

def math_chain(z,s):
    # Operator stack over the already validated grammar. Products have a fixed right factor.
    vals,ops=[],[]
    priority={'+':1,'-':1,'*':2}
    def reduce_top():
        op=ops.pop()
        b,a=vals.pop(),vals.pop()
        if op=='*':
            vals.append(z.eq(0,{a:z.x[b]}))
        else:
            vals.append(z.eq(0,{a:1,b:(1 if op=='+' else -1)}))
    for t in re.findall(r'[0-9]+|[^ 0-9]',s):
        if t.isdigit(): vals.append(z.eq(int(t)))
        elif t=='(': ops.append(t)
        elif t==')':
            while ops[-1]!='(': reduce_top()
            ops.pop()
        else:
            while ops and ops[-1]!='(' and priority[ops[-1]]>=priority[t]: reduce_top()
            ops.append(t)
    while ops: reduce_top()
    require(len(vals)==1,'stack shape')
    return vals[0]

def numeric(z,f,d,trace):
    if f=='MATH':
        k=math_chain(z,d['expr'])
    elif f=='BASE':
        k=z.eq(0)
        for ch in d['numeral']:
            digit=ord(ch)-(48 if ord(ch)<58 else 55)
            k=z.eq(digit,{k:d['base']})
    elif f=='SERIES':
        p=d['order']+1
        terms=d['terms']
        for v in terms[:p]: z.eq(v)
        for i in range(p,len(terms)+1):
            k=z.eq(0,{i-j:(-1)**(j+1)*comb(p,j) for j in range(1,p+1)})
        require(z.x[:-1]==terms,'series constraints')
    else:
        raise ValueError('unsupported family')
    require(str(z.x[k])==trace['answer'],'numeric trace')
    return dict(output=k,changes=[['x',k,z.x[k]+1,'numeric_result']])

def compile_case(case,trace):
    z=Model()
    f,d=case['family'],case['data']
    if f=='SPELL': index=spell(z,d,trace)
    elif f=='CAPS': index=caps(z,d,trace)
    else: index=numeric(z,f,d,trace)
    doc=z.document()
    index['changes'].append(['y',0,int(doc['certificate']['y'][0])+1,'dual_weight'])
    return doc,index

def variants(doc,index):
    yield 'valid',doc
    for vector,i,value,label in index['changes']:
        mutant=deepcopy(doc)
        require(mutant['certificate'][vector][i]!=str(value),'unchanged witness')
        mutant['certificate'][vector][i]=str(value)
        yield label,mutant

def arithmetic_ok(doc):
    """Secondary integer check of feasibility, stationarity and zero gap."""
    p,w=doc['problem'],doc['certificate']
    a=[[int(q) for q in r] for r in p['A']]
    b,c,x,y=([int(t) for t in v] for v in (p['b'],p['c'],w['x'],w['y']))
    def dot(u,v): return sum(t*s for t,s in zip(u,v,strict=True))
    return (all(dot(row,x)<=v for row,v in zip(a,b,strict=True)) and min(y)>=0
            and [dot(col,y) for col in zip(*a,strict=True)]==c and dot(c,x)==dot(b,y))
