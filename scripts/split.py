"""Seeded dev/test split: by group (no leakage between duplicates), stratified by scenario.

    python -m scripts.split   ->  data/dev.jsonl, data/test.jsonl
"""
import hashlib
import json
import random
from pathlib import Path

from scripts.generate_claims import OUT, write_jsonl

SEED = 7
TEST_SHARE = 1 / 3
DEV, TEST = Path("data/dev.jsonl"), Path("data/test.jsonl")


def split(rows: list[dict], seed: int = SEED) -> tuple[list[dict], list[dict]]:
    groups: dict[str, set] = {}
    for r in rows:
        groups.setdefault(r["scenario"], set()).add(r["group"])
    rng = random.Random(seed)
    test_ids: set = set()
    for scenario in sorted(groups):
        ids = sorted(groups[scenario])
        rng.shuffle(ids)
        test_ids.update(ids[: round(len(ids) * TEST_SHARE)])
    return ([r for r in rows if r["group"] not in test_ids],
            [r for r in rows if r["group"] in test_ids])


if __name__ == "__main__":
    dev, test = split([json.loads(line) for line in OUT.read_text(encoding="utf-8").splitlines()])
    write_jsonl(DEV, dev)
    write_jsonl(TEST, test)
    print(f"dev={len(dev)} test={len(test)}")
    print(f"sha256 {TEST}: {hashlib.sha256(TEST.read_bytes()).hexdigest()}")
