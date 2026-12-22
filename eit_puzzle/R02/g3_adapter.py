#!/usr/bin/env python3
"""Proposed R02 file bridge. Never runs a solver, authenticates a build or qualifies G3."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

BLIND = Path(__file__).resolve().parent / "blind"
PROTOCOL = "eit.puzzle.r02.exchange.v1"
FAMILIES = (("S", "SPELL", 16), ("C", "CAPS", 16), ("M", "MATH", 10),
            ("B", "BASE", 10), ("D", "SERIES", 12))
IDS = {f"{p}{i:02d}": family for p, family, n in FAMILIES for i in range(1, n + 1)}


def check(ok, message):
    if not ok:
        raise ValueError(message)


def exact(obj, keys):
    check(type(obj) is dict and set(obj) == set(keys.split()), "invalid object fields")


def unique(pairs):
    obj = dict(pairs)
    check(len(obj) == len(pairs), "duplicate JSON key")
    return obj


def reject_number(_):
    raise ValueError("integer JSON numbers only")


def parse(data):
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique,
                      parse_float=reject_number, parse_constant=reject_number)


def encode(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":")).encode("utf-8")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(path, limit=4 << 20):
    check(not path.is_symlink() and path.is_file(), "expected a regular input file")
    with path.open("rb") as fh:
        raw = fh.read(limit + 1)
    check(0 < len(raw) <= limit, "empty or oversized file")
    return raw


def request():
    bank = read(BLIND / "cases.json")
    rules = read(BLIND / "RULES.md")
    cases = parse(bank)
    check(type(cases) is list and len(cases) == len(IDS), "wrong case count")
    rows = []
    for key, case in zip(IDS, cases):
        exact(case, "id family data")
        check(case["id"] == key and case["family"] == IDS[key]
              and type(case["data"]) is dict, "unexpected case or order")
        rows.append(dict(case, case_sha256=digest(encode(case))))
    return dict(protocol=PROTOCOL, publication="HOLD", dataset_sha256=digest(bank),
                rules_sha256=digest(rules), rules=rules.decode("utf-8"), cases=rows)


def import_results(path, req, stamp):
    body = parse(read(path))
    exact(body, "protocol publication dataset_sha256 request_sha256 run results")
    for field in ("protocol", "publication", "dataset_sha256"):
        check(body[field] == req[field], "mismatched " + field)
    check(body["request_sha256"] == stamp, "request mismatch")
    run = body["run"]
    exact(run, "engine build run_id exit_code log_sha256")
    for field in ("engine", "build", "run_id"):
        value = run[field]
        check(type(value) is str and 0 < len(value) <= 160 and value == value.strip()
              and value.isascii() and value.isprintable(), "invalid " + field)
    check(type(run["exit_code"]) is int and run["exit_code"] == 0, "run exit was not integer zero")
    log = read(path.with_name(path.name + ".log"), 64 << 20)
    check(log.strip() and digest(log) == run["log_sha256"], "raw log mismatch")
    rows = body["results"]
    check(type(rows) is list and len(rows) == len(IDS), "incomplete result count")
    hashes = {row["id"]: row["case_sha256"] for row in req["cases"]}
    answers = {}
    for row in rows:
        exact(row, "id case_sha256 answer")
        key = row["id"]
        check(type(key) is str and key in hashes and key not in answers, "unknown or repeated ID")
        check(row["case_sha256"] == hashes[key], "case mismatch")
        check(type(row["answer"]) is str, "answer must be a string")
        answers[key] = row["answer"]
    check(answers.keys() == IDS.keys(), "missing case ID")
    return answers, run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    subs.add_parser("export").add_argument("out", type=Path)
    imp = subs.add_parser("import")
    imp.add_argument("response", type=Path)
    imp.add_argument("out", type=Path)
    args = parser.parse_args()
    try:
        req = request()
        payload = encode(req) + b"\n"
        stamp = digest(payload)
        receipt = dict(protocol=PROTOCOL, request_sha256=stamp, publication="HOLD",
                       case_count=len(IDS), transport=args.command, qualification="UNVERIFIED",
                       adapter_native_execution="NOT_RUN")
        if args.command == "import":
            answers, run = import_results(args.response, req, stamp)
            payload = encode(answers) + b"\n"
            receipt.update(declared_run=run, predictions_sha256=digest(payload))
        with args.out.open("xb") as fh:
            fh.write(payload)
        print(json.dumps(receipt, sort_keys=True))
        return 0
    except (OSError, ValueError, RecursionError) as ex:
        print(json.dumps({"rejected": str(ex), "publication": "HOLD"}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
