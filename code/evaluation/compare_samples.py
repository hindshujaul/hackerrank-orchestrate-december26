"""Compare an agent run on the 37 sample requests with the worked plans in sample_output.csv.

  python code/evaluation/compare_samples.py runs/sample_output.csv [dataset/sample_output.csv]

Scores the decision fields that have one right answer (allocations, unallocated budget) and
reports overlap for cited sources and comparison IDs. Used only for development: the worked
plans are never read by the agent.
"""
import csv
import json
import sys
from pathlib import Path


def alloc_set(cell: str) -> dict[tuple[str, str], float]:
    return {(a["ad_variant_id"], a["scope"]["scope_id"]): float(a["allocation_usd"]) for a in json.loads(cell or "[]")}


def ids(cell: str, key: str) -> set[str]:
    return {str(x.get(key)) for x in json.loads(cell or "[]") if x.get(key)}


def main() -> None:
    pred_p = Path(sys.argv[1])
    gold_p = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).resolve().parents[2] / "dataset" / "sample_output.csv"
    gold = {r["case_id"]: r for r in csv.DictReader(gold_p.open(encoding="utf-8"))}
    pred = {r["case_id"]: r for r in csv.DictReader(pred_p.open(encoding="utf-8"))}
    n = exact = unalloc_ok = keys_ok = 0
    ev_recall, cmp_recall = [], []
    lines = []
    for cid, g in gold.items():
        p = pred.get(cid)
        if not p:
            lines.append(f"| {cid} | missing | | | |")
            continue
        n += 1
        ga, pa = alloc_set(g["allocations_json"]), alloc_set(p["allocations_json"])
        same_keys = set(ga) == set(pa)
        same = same_keys and all(abs(ga[k] - pa[k]) < 0.51 for k in ga)
        un = abs(float(g["unallocated_budget_usd"] or 0) - float(p["unallocated_budget_usd"] or 0)) < 0.51
        exact += same; keys_ok += same_keys; unalloc_ok += un
        ge, pe = ids(g["evidence_refs_json"], "source_id"), ids(p["evidence_refs_json"], "source_id")
        gc, pc = ids(g["comparisons_json"], "comparison_id"), ids(p["comparisons_json"], "comparison_id")
        if ge: ev_recall.append(len(ge & pe) / len(ge))
        if gc: cmp_recall.append(len(gc & pc) / len(gc))
        lines.append(f"| {cid} | {'yes' if same else ('ads/scopes only' if same_keys else 'no')} | {'yes' if un else 'no'} | "
                     f"{len(ge & pe)}/{len(ge)} | {sorted(set(pa.items()) - set(ga.items())) or ''} |")
    avg = lambda xs: sum(xs) / len(xs) if xs else float("nan")
    print(f"cases scored: {n}/{len(gold)}")
    print(f"allocation exact match: {exact}/{n}   same ads+scopes: {keys_ok}/{n}   unallocated within $0.50: {unalloc_ok}/{n}")
    print(f"evidence source recall: {avg(ev_recall):.2f}   completed-comparison recall: {avg(cmp_recall):.2f}")
    print("\n| case | allocation | unallocated | evidence ids | extra/different allocations |\n| --- | --- | --- | --- | --- |")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
