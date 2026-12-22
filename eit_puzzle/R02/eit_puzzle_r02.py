#!/usr/bin/env python3
"""Local EIT Puzzle R02 predictor and exact scorer. No external dependencies.
solve and inspect read only the supplied input. score requires a separate key.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import re

FAMILIES = dict(S='SPELL', C='CAPS', M='MATH', B='BASE', D='SERIES')
IDS = [f'{prefix}{i:02d}' for prefix,n in zip(FAMILIES,[16,16,10,10,12]) for i in range(1,n+1)]
DIGITS = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'
PIN = '7434e80cdecebca2a308d28d1934e1c612850796d411e89a10762eb08b2a7887'
KEY_PIN = 'dab0b8f4700c691f813511b575cc1c8dd446a1983f753ea81f5246819a62613a'

class Invalid(ValueError):
    """Input outside the written contract."""

def check(ok,reason='INVALID'):
    if not ok:
        raise Invalid(reason)

def pairs(items):
    obj={}
    for k,v in items:
        check(k not in obj,'duplicate key')
        obj[k]=v
    return obj

def nofloat(_):
    raise Invalid('exact integers only')

def read(path, pin=None):
    b=Path(path).read_bytes()
    check(len(b)<=1048576,'oversize input')
    check(pin is None or hashlib.sha256(b).hexdigest()==pin,'digest mismatch')
    return json.loads(b.decode('utf-8'),object_pairs_hook=pairs,parse_float=nofloat,parse_constant=nofloat)

def scalar(s):
    return type(s) is str and not re.search(r'[\ud800-\udfff]',s)

def fields(d,*names):
    check(type(d) is dict and set(d)==set(names),'incorrect fields')

def edit(a,b):
    # Prefix matrix, unit insert/delete/replace. No transposition.
    table=[[0]*(len(b)+1) for _ in range(len(a)+1)]
    for i in range(len(a)+1):
        table[i][0]=i
    for j in range(len(b)+1):
        table[0][j]=j
    for i,x in enumerate(a,1):
        for j,y in enumerate(b,1):
            table[i][j]=min(1+table[i-1][j],1+table[i][j-1],table[i-1][j-1]+(x!=y))
    return table[-1][-1]

def math_value(s):
    check(scalar(s) and re.fullmatch(r'[0-9 ()+*-]{1,120}',s))
    check(not re.search(r'(?<![0-9])0[0-9]',s),'leading zero')
    try:
        tree=ast.parse(s.strip(' '),mode='eval')
    except SyntaxError as ex:
        raise Invalid('malformed arithmetic') from ex
    def visit(node):
        if type(node) is ast.Constant and type(node.value) is int:
            return node.value
        check(type(node) is ast.BinOp and type(node.op) in (ast.Add,ast.Sub,ast.Mult))
        a,b=visit(node.left),visit(node.right)
        if type(node.op) is ast.Add:
            return a+b
        if type(node.op) is ast.Sub:
            return a-b
        return a*b
    return visit(tree.body)

def solve_one(case):
    fields(case,'id','family','data')
    f,d=case['family'],case['data']
    check(scalar(case['id']) and scalar(f))
    if f=='SPELL':
        fields(d,'word','choices')
        a,words=d['word'],d['choices']
        check(type(words) is list and 2<=len(words)<=6)
        check(all(scalar(w) and re.fullmatch('[a-z]{0,12}',w) for w in [a]+words))
        check(len(set(words))==len(words))
        dist=[edit(a,w) for w in words]
        result=','.join(str(i) for i,v in enumerate(dist) if v==min(dist))
        return dict(answer=result,distances=dist)
    if f=='CAPS':
        fields(d,'text')
        s=d['text']
        check(scalar(s) and len(s)<=200)
        selected=[m for m in re.finditer(r'[A-Za-z]+',s) if 'A'<=m[0][0]<='Z']
        return dict(answer=' '.join(m[0] for m in selected),spans=[list(m.span()) for m in selected])
    if f=='MATH':
        fields(d,'expr')
        return dict(answer=str(math_value(d['expr'])))
    if f=='BASE':
        fields(d,'base','numeral')
        b,s=d['base'],d['numeral']
        check(type(b) is int and 2<=b<=36 and scalar(s) and 1<=len(s)<=64)
        check(all(ch in DIGITS[:b] for ch in s))
        return dict(answer=str(int(s,b)))
    if f=='SERIES':
        fields(d,'order','terms')
        k,row=d['order'],d['terms']
        check(type(k) is int and 0<=k<=5 and type(row) is list and k+2<=len(row)<=12)
        check(all(type(n) is int and abs(n)<=1000000 for n in row))
        value=row[-1]
        for _ in range(k):
            row=[v-u for u,v in zip(row,row[1:])]
            value+=row[-1]
        check(len(set(row))==1,'nonconstant final row')
        return dict(answer=str(value))
    raise Invalid('unknown family')

def inspect(cases):
    check(type(cases) is list)
    out={}
    for case in cases:
        check(type(case) is dict and scalar(case.get('id')) and case['id'] not in out)
        try:
            out[case['id']]=solve_one(case)
        except Invalid:
            out[case['id']]={'error':'INVALID'}
    return out

def solve(cases):
    check([c['id'] for c in cases]==IDS)
    return {c['id']:solve_one(c)['answer'] for c in cases}

def score(predictions,key):
    check(type(key) is dict and set(key)==set(IDS) and all(scalar(a) for a in key.values()),'invalid key')
    check(type(predictions) is dict and set(predictions)<=set(key),'unknown IDs or wrong payload')
    check(all(v is None or scalar(v) for v in predictions.values()),'string or null required')
    result={}
    for i in IDS:
        p=predictions.get(i)
        result[i]='OMITTED' if p is None else ('MATCH' if p==key[i] else 'MISMATCH')
    return dict(total=len(IDS),matched=list(result.values()).count('MATCH'),
                omitted=list(result.values()).count('OMITTED'),
                mismatched=list(result.values()).count('MISMATCH'),
                family={f:sum(result[i]=='MATCH' for i in IDS if i[0]==k) for k,f in FAMILIES.items()},
                by_case=result)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='action',required=True)
    for name in ['inspect','solve','score']:
        cmd=sub.add_parser(name)
        cmd.add_argument('input',type=Path)
        if name=='score':
            cmd.add_argument('--key',required=True,type=Path)
    args=p.parse_args()
    incoming=read(args.input,PIN if args.action=='solve' else None)
    if args.action=='solve':
        result=solve(incoming)
    elif args.action=='inspect':
        result=inspect(incoming)
    else:
        result=score(incoming,read(args.key,KEY_PIN))
    print(json.dumps(result,ensure_ascii=True,sort_keys=True,indent=2))

if __name__=='__main__':
    try:
        main()
    except (OSError,ValueError,RecursionError,KeyError,TypeError) as exc:
        raise SystemExit(f'Input rejected: {exc}')
