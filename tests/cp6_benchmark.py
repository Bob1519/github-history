"""Checkpoint 6: rolling-window (new) vs single-pass (old) summarization, plus noise filter v1 vs v2.

The single-pass pipeline (CP4/CP5) retrieves ~20 commits for the whole range, however large it is.
The rolling pipeline (src/pipeline/rolling_pipeline.py) cuts the range into chronological windows
of 100 commits, retrieves ~20 commits per window and grows one Living Document window by window.

Main range: fastapi/fastapi 0.95.0 -> 0.103.0, 424 commits (4 windows: the 24-commit tail merges into
window 4), 23 changelog milestones
(tests/test_ground_truth/fastapi_095_103_*). The CP5 ranges (flask, fastapi, requests, tqdm,
96-155 commits, 1-2 windows) can be added with --repos.

Configs (same retrieval settings everywhere: per-commit chunks, noise filter, forced first/last
commit + README, the 5 CP4 queries, k=5 per query):
    single_v1    CP5 single pass, filter v1        <- the old method
    single_v2    single pass, filter v2            <- isolates the filter change
    rolling_v1   rolling window, filter v1         <- isolates the window change
    rolling_v2   rolling window, filter v2         <- the new method

Part 1 (no OpenAI cost): for each config, the commits that would reach the LLM, which milestones
they cover (overall and by position in the range), context precision, LLM calls, chars per call.
Part 2 (gpt-4o-mini, skipped with --retrieval-only): summaries for single_v1, single_v2 and
rolling_v2, each judged against the ground truth and re-scored in code (src/evaluation/rescore.py).

Run from the repo root:
    python tests/cp6_benchmark.py --retrieval-only                 # part 1 only, free
    python tests/cp6_benchmark.py --max-seq-length 512             # parts 1 + 2 (a few cents)
    python tests/cp6_benchmark.py --repos fastapi_large flask --repeats 1

Outputs: tests/test_output/cp6/<repo>/ (summaries, per-window living documents, judge audits,
results.json) and tests/test_output/cp6/rolling_results.{md,json}.
"""
import argparse
import json
import os
import statistics
import time
from pathlib import Path

from cp4_common import EMBEDDERS, ROOT, embedder_tag, make_embedder
from cp5_benchmark import REPOS as CP5_REPOS
from dotenv import load_dotenv
from github_api.github_api import GitHubAPI
from pipeline.cp4_pipeline import MULTI_QUERIES, CP4Pipeline, RetrievalConfig
from pipeline.rolling_pipeline import DEFAULT_WINDOW_SIZE, RollingConfig, RollingPipeline

OUT_DIR = ROOT / "tests" / "test_output" / "cp6"
GT_DIR = Path("tests/test_ground_truth")

REPOS = {
    "fastapi_large": {
        "owner": "fastapi", "repo": "fastapi",
        "newest": "415eb1405a5bc93a32e14c15d690517c95d26743",  # 0.103.0
        "oldest": "d666ccb62216e45ca78643b52c235ba0d2c53986",  # 0.95.0
        "range": "0.95.0 -> 0.103.0",
        "ground_truth": GT_DIR / "fastapi_095_103_ground_truth.md",
        "labels": GT_DIR / "fastapi_095_103_retrieval_labels.json",
    },
    **CP5_REPOS,
}

CONFIGS = {  # name: (rolling?, filter version)
    "single_v1": (False, "v1"),
    "single_v2": (False, "v2"),
    "rolling_v1": (True, "v1"),
    "rolling_v2": (True, "v2"),
}
E2E_CONFIGS = ["single_v1", "single_v2", "rolling_v2"]
short = lambda s: s[:7]


def retrieval_kwargs():
    return dict(chunking="per_commit", use_filter=True, force_include=True, queries=MULTI_QUERIES, k=5)


def coverage(got_short: set, labels, position: dict):
    covered = [m["id"] for m in labels if got_short & set(m["relevant"])]
    relevant = {r for m in labels for r in m["relevant"]}
    by_milestone = []
    for m in labels:
        pos = [position[r] for r in m["relevant"] if r in position]
        by_milestone.append({"id": m["id"], "version": m.get("version"), "covered": m["id"] in covered,
                             "position": round(min(pos), 3) if pos else None})
    return {
        "milestones_covered": len(covered), "milestones_total": len(labels),
        "missed_ids": [m["id"] for m in labels if m["id"] not in covered],
        "relevant_commits_in_context": len(got_short & relevant),
        "context_precision": round(len(got_short & relevant) / len(got_short), 3) if got_short else 0.0,
        "by_milestone": by_milestone,
    }


def part1(name, spec, args, embed, tag):
    labels = json.load(open(spec["labels"]))["milestones"]
    github = GitHubAPI(spec["owner"], spec["repo"], os.getenv("GITHUB_API_KEY"))
    all_shas = github.fetch_all_commit_shas()
    rng = all_shas[all_shas.index(spec["newest"]):all_shas.index(spec["oldest"]) + 1]
    # 0.0 = oldest commit of the range, 1.0 = newest
    position = {short(s): 1 - i / max(1, len(rng) - 1) for i, s in enumerate(rng)}
    out = {"repo": f"{spec['owner']}/{spec['repo']}", "range": spec["range"], "range_commits": len(rng),
           "history_commits": len(all_shas), "num_milestones": len(labels), "embedder": tag,
           "window_size": args.window_size, "configs": {}}
    missing = sorted({r for m in labels for r in m["relevant"]} - set(position))
    if missing:
        out["labelled_commits_missing_from_range"] = missing
    for cfg_name, (is_rolling, fv) in CONFIGS.items():
        t0 = time.perf_counter()
        if is_rolling:
            pipe = RollingPipeline(github, embed, spec["newest"], spec["oldest"], embedder_name=tag, filter_version=fv)
            plans = pipe.retrieve_windows(RollingConfig(cfg_name, window_size=args.window_size, **retrieval_kwargs()))
            got = [s for p in plans for s in p["shas"]]
            kept = sum(len(p["pipe"].kept_shas) for p in plans)
            calls = len(plans)
            window_chars = [len(p["context"]) for p in plans]
            per_window = [{"commits": len(p["window_shas"]), "kept": len(p["pipe"].kept_shas),
                           "retrieved": len(p["shas"]), "context_chars": len(p["context"]),
                           "covered": coverage({short(s) for s in p["shas"]}, labels, position)["milestones_covered"]}
                          for p in plans]
        else:
            pipe = CP4Pipeline(github, embed, spec["newest"], spec["oldest"], embedder_name=tag, filter_version=fv)
            cfg = RetrievalConfig(cfg_name, **retrieval_kwargs())
            shas = pipe.retrieve(cfg)
            got, kept, calls = shas, len(pipe.kept_shas), 1
            window_chars = [len(pipe.build_context(cfg, shas))]
            per_window = None
        cov = coverage({short(s) for s in got}, labels, position)
        out["configs"][cfg_name] = {
            "rolling": is_rolling, "filter_version": fv, "kept_commits": kept,
            "commits_in_context": len(set(got)), "llm_calls": calls,
            "max_window_context_chars": max(window_chars), "total_window_context_chars": sum(window_chars),
            **cov, "per_window": per_window, "seconds": round(time.perf_counter() - t0, 1),
        }
        c = out["configs"][cfg_name]
        print(f"[{name}] {cfg_name:11s} kept {kept:4d} | in context {c['commits_in_context']:3d} | "
              f"covered {c['milestones_covered']}/{c['milestones_total']} | precision {c['context_precision']} | "
              f"calls {calls} | max chars/call {max(window_chars):,}")
    return out


def part2(name, spec, args, embed, tag, out_dir, llm_key):
    from evaluation.rescore import parse_judge_json, rescore
    from llm_api.llm_client import LLMClient

    ground_truth = spec["ground_truth"].read_text(encoding="utf-8")
    judge = LLMClient(llm_key, prompt_file=Path("src/llm_api/evaluator_prompt.md"))
    github = GitHubAPI(spec["owner"], spec["repo"], os.getenv("GITHUB_API_KEY"))
    results = {}
    for cfg_name in E2E_CONFIGS:
        is_rolling, fv = CONFIGS[cfg_name]
        runs = []
        for i in range(1, args.repeats + 1):
            print(f"  [{name}/{cfg_name}] run {i}/{args.repeats}: summarizing...")
            if is_rolling:
                pipe = RollingPipeline(github, embed, spec["newest"], spec["oldest"], embedder_name=tag, filter_version=fv)
                res = pipe.summarize(RollingConfig(cfg_name, window_size=args.window_size, **retrieval_kwargs()), llm_key)
                (out_dir / f"{cfg_name}_run{i}_windows.json").write_text(json.dumps(res["windows"], indent=2), encoding="utf-8")
                calls, max_chars = res["llm_calls"], res["max_call_chars"]
            else:
                pipe = CP4Pipeline(github, embed, spec["newest"], spec["oldest"], embedder_name=tag, filter_version=fv)
                res = pipe.summarize(RetrievalConfig(cfg_name, **retrieval_kwargs()), llm_key)
                calls, max_chars = 1, res["context_chars"]
            (out_dir / f"{cfg_name}_run{i}.md").write_text(res["response"], encoding="utf-8")
            raw = judge.generate_content(f"Ground Truth: {ground_truth} \n\nGenerated Summary: {res['response']}")
            try:
                audit = parse_judge_json(raw)
                score = rescore(audit)
            except (ValueError, json.JSONDecodeError):
                audit, score = {"unparsed": raw}, None
            json.dump(audit, open(out_dir / f"{cfg_name}_run{i}_eval.json", "w"), indent=2)
            runs.append({"score": score, "words": len(res["response"].split()), "llm_calls": calls,
                         "max_call_chars": max_chars, "total_chars": res["context_chars"]})
            print(f"     -> {score}")
        ok = [r for r in runs if r["score"]]
        mean = lambda k: round(statistics.mean(r["score"][k] for r in ok), 3) if ok else None
        results[cfg_name] = {"mean_recall": mean("recall"), "mean_precision": mean("precision"),
                             "mean_f1": mean("f1"), "f1_runs": [r["score"]["f1"] for r in ok],
                             "unparsed_runs": len(runs) - len(ok), "runs": runs}
    return results


def write_markdown(reports, args):
    md = ["# CP6 rolling window vs single pass", "",
          f"Embedder: {reports[next(iter(reports))]['embedder']}; window size {args.window_size}; "
          "retrieval per window/pass: per-commit chunks, noise filter, forced first/last commit + README, "
          "5 CP4 queries, k=5.", "",
          "## 1. What reaches the LLM (no OpenAI cost)", "",
          "| Repo | Commits | Config | Kept after filter | Commits in context | Milestones covered | Context precision | LLM calls | Max chars per call* |",
          "|---|---|---|---|---|---|---|---|---|"]
    for name, r in reports.items():
        for cfg, c in r["configs"].items():
            md.append(f"| {name} | {r['range_commits']} | {cfg} | {c['kept_commits']} | {c['commits_in_context']} | "
                      f"{c['milestones_covered']}/{c['milestones_total']} | {c['context_precision']} | {c['llm_calls']} | "
                      f"{c['max_window_context_chars']:,} |")
    md += ["", "*Commit context only. In a rolling run, windows 2+ also carry the Living Document "
           "(the update prompt targets 1,500-2,500 words, about 10-17k chars).", "",
           "## Milestones missed", ""]
    for name, r in reports.items():
        for cfg, c in r["configs"].items():
            md.append(f"- {name} / {cfg}: {', '.join(c['missed_ids']) or 'none'}")
    md += ["", "## Coverage by position in the range (oldest third / middle / newest third)", "",
           "| Repo | Config | Oldest third | Middle third | Newest third |", "|---|---|---|---|---|"]
    for name, r in reports.items():
        for cfg, c in r["configs"].items():
            cells = []
            for lo, hi in ((0, 1 / 3), (1 / 3, 2 / 3), (2 / 3, 1.01)):
                ms = [m for m in c["by_milestone"] if m["position"] is not None and lo <= m["position"] < hi]
                cells.append(f"{sum(m['covered'] for m in ms)}/{len(ms)}" if ms else "-")
            md.append(f"| {name} | {cfg} | " + " | ".join(cells) + " |")
    if any("end_to_end" in r for r in reports.values()):
        md += ["", f"## 2. End-to-end summaries judged against the ground truth ({args.repeats} run(s) each, gpt-4o-mini)", "",
               "Recall/precision/F1 recomputed in code from the judge's per-item labels.", "",
               "| Repo | Config | LLM calls | Max chars per call | Words | Recall | Precision | F1 (mean) | F1 per run |",
               "|---|---|---|---|---|---|---|---|---|"]
        for name, r in reports.items():
            for cfg, c in r.get("end_to_end", {}).items():
                run0 = c["runs"][0]
                words = round(statistics.mean(x["words"] for x in c["runs"]))
                md.append(f"| {name} | {cfg} | {run0['llm_calls']} | {run0['max_call_chars']:,} | {words} | "
                          f"{c['mean_recall']} | {c['mean_precision']} | {c['mean_f1']} | {c['f1_runs']} |")
    path = OUT_DIR / f"rolling_results{suffix(args)}.md"
    path.write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


def suffix(args):
    tag = embedder_tag(args.embedder, args.max_seq_length)
    return "" if tag in ("bge-m3", "bge-m3-512") else f"_{tag}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repos", nargs="+", default=["fastapi_large"], choices=list(REPOS))
    ap.add_argument("--retrieval-only", action="store_true", help="part 1 only (no OpenAI)")
    ap.add_argument("--repeats", type=int, default=2)
    ap.add_argument("--window-size", type=int, default=DEFAULT_WINDOW_SIZE)
    ap.add_argument("--embedder", default="bge-m3", choices=EMBEDDERS)
    ap.add_argument("--max-seq-length", type=int, default=None,
                    help="truncate embedding inputs (512 recommended for bge-m3 on CPU)")
    args = ap.parse_args()
    load_dotenv()
    os.chdir(ROOT)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    llm_key = os.getenv("OPENAI_API_KEY")
    if not args.retrieval_only and not llm_key:
        raise SystemExit("OPENAI_API_KEY is not set; add it to .env or pass --retrieval-only")
    tag = embedder_tag(args.embedder, args.max_seq_length)
    embed = make_embedder(args.embedder, args.max_seq_length)

    reports = {}
    for name in args.repos:
        spec = REPOS[name]
        out_dir = OUT_DIR / name
        out_dir.mkdir(parents=True, exist_ok=True)
        print(f"\n===== {name}: {spec['owner']}/{spec['repo']} {spec['range']} =====")
        reports[name] = part1(name, spec, args, embed, tag)
        if not args.retrieval_only:
            reports[name]["end_to_end"] = part2(name, spec, args, embed, tag, out_dir, llm_key)
        json.dump(reports[name], open(out_dir / f"results{suffix(args)}.json", "w"), indent=2)
        write_markdown(reports, args)  # refresh after every repo, so an interrupted run still leaves a table
    json.dump(reports, open(OUT_DIR / f"rolling_results{suffix(args)}.json", "w"), indent=2)


if __name__ == "__main__":
    main()
