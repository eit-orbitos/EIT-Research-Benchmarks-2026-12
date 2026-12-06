"""Grade one portable result map against the versioned inputs and public answer key."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def unique_object(pairs):
    result = {}
    for key,value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key {key!r}")
        result[key] = value
    return result


def invalid_constant(token):
    raise ValueError(f"Non-finite value {token}")


def read_json(path):
    return json.loads(path.read_text(), object_pairs_hook=unique_object, parse_constant=invalid_constant)


def grade(path):
    for line in (ROOT/'fixture_pins.sha256').read_text().splitlines():
        digest, name = line.split('  ')
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Fixture digest mismatch: {name}")
    fixtures = read_json(ROOT/'inputs.json')['cases']
    expected = read_json(ROOT/'expected.json')
    submitted = read_json(path)
    if not isinstance(submitted,dict):
        raise ValueError("The submission must be a JSON object keyed by case ID")
    ordered_ids = [case['id'] for case in fixtures]
    if len(ordered_ids) != len(set(ordered_ids)) or set(expected) != set(ordered_ids):
        raise ValueError("Case IDs and answer key do not match")
    rows = []
    for key in ordered_ids:
        if key not in submitted:
            status = 'missing'
        elif json.dumps(submitted[key],sort_keys=True) == json.dumps(expected[key],sort_keys=True):
            status = 'match'
        else:
            status = 'mismatch'
        rows.append({'id':key,'status':status})
    extra = sorted(submitted.keys() - expected.keys())
    matched = sum(r['status']=='match' for r in rows)
    return dict(matched=matched,total=len(rows),extra=extra,cases=rows,passed=matched==len(rows) and not extra)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('submission',type=Path)
    try:
        result=grade(parser.parse_args().submission)
    except (OSError,ValueError,TypeError) as exc:
        parser.exit(2,f"Input error: {exc}\n")
    print(json.dumps(result,indent=2))
    raise SystemExit(0 if result['passed'] else 1)
