"""Run a pipeline over the policy corpus and save one JSON record per document.

Usage (from any directory):
  python src/run.py --pipeline multi --version v1 --run r1
  python src/run.py --pipeline single --version v1 --run r1 --ids stonybrook,mit

Output: runs/<pipeline>_<version>_<run>/<id>.json. Existing records are skipped,
so an interrupted run can be resumed by running the same command again.
"""
import argparse
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pipeline  # noqa: E402

ROOT = pipeline.ROOT


def all_ids():
    return sorted(f[:-4] for f in os.listdir(pipeline.RAW) if f.endswith(".txt"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pipeline", choices=["multi", "single"], required=True)
    ap.add_argument("--version", required=True)
    ap.add_argument("--run", default="r1")
    ap.add_argument("--ids", default="all")
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()

    ids = all_ids() if a.ids == "all" else a.ids.split(",")
    out_dir = os.path.join(ROOT, "runs", f"{a.pipeline}_{a.version}_{a.run}")
    os.makedirs(out_dir, exist_ok=True)
    todo = [i for i in ids if not os.path.exists(os.path.join(out_dir, i + ".json"))]
    fn = pipeline.run_multi if a.pipeline == "multi" else pipeline.run_single
    print(f"{len(todo)} to run ({len(ids) - len(todo)} already done) -> {out_dir}")

    t0, failed = time.time(), []
    with ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(fn, a.version, i): i for i in todo}
        for f in as_completed(futs):
            pid = futs[f]
            try:
                rec = f.result()
            except Exception as e:  # noqa: BLE001 (report and continue with the rest)
                failed.append(pid)
                print(f"  FAIL {pid}: {e}")
                continue
            with open(os.path.join(out_dir, pid + ".json"), "w", encoding="utf-8") as fh:
                json.dump(rec, fh, indent=1, ensure_ascii=False)
            labels = " ".join(rec["final"][d]["label"] for d in pipeline.DIMS)
            print(f"  ok {pid:12s} {len(rec['calls'])} calls  {labels}")
    print(f"done in {time.time() - t0:.0f}s, failed: {failed or 'none'}")


if __name__ == "__main__":
    main()
