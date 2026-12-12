"""Unit tests for the Checkpoint 6 rolling-window pipeline (src/pipeline/rolling_pipeline.py).

Offline: synthetic repository in a temp github_cache/, recording LLM, hashing embedder (see
conftest.py). Run from the repo root:  python -m pytest -v
"""
import json

import pytest

from github_api.github_api import GitHubAPI
from pipeline.cp4_pipeline import MULTI_QUERIES, CP4Pipeline, RetrievalConfig
from pipeline.rolling_pipeline import MIN_TAIL_FRACTION, RollingConfig, RollingPipeline

CFG = dict(chunking="per_commit", use_filter=True, force_include=True, queries=MULTI_QUERIES, k=5)


def rolling(shas, embed, **kw):
    gh = GitHubAPI("synth", "synthrepo")
    return RollingPipeline(gh, embed, newest_sha=shas[0], oldest_sha=shas[-1], embedder_name="hashing", **kw)


# ---------------- window construction ----------------

@pytest.mark.parametrize("n, size, expected", [
    (230, 100, [100, 100, 30]),   # tail of 30 >= 25% of 100: kept as its own window
    (201, 100, [100, 101]),       # tail of 1 < 25%: merged into the previous window
    (224, 100, [100, 124]),       # tail of 24 < 25: merged
    (225, 100, [100, 100, 25]),   # tail of exactly 25% is kept
    (100, 100, [100]),            # exactly one window
    (40, 100, [40]),              # range smaller than a window
    (500, 100, [100] * 5),
])
def test_window_sizes(synth_repo, counting_embedder, n, size, expected):
    shas = synth_repo(n)
    windows = rolling(shas, counting_embedder)._chronological_windows(size)
    assert [len(w) for w in windows] == expected


def test_windows_partition_range_in_chronological_order(synth_repo, counting_embedder):
    shas = synth_repo(230)  # newest first
    windows = rolling(shas, counting_embedder)._chronological_windows(100)
    flat = [s for w in windows for s in w]
    assert flat == list(reversed(shas)), "every commit exactly once, oldest -> newest"


def test_small_tail_merge_can_be_disabled(synth_repo, counting_embedder):
    shas = synth_repo(201)
    windows = rolling(shas, counting_embedder)._chronological_windows(100, merge_small_tail=False)
    assert [len(w) for w in windows] == [100, 100, 1]


def test_subrange_only_windows_the_selected_commits(synth_repo, counting_embedder):
    shas = synth_repo(300)
    gh = GitHubAPI("synth", "synthrepo")
    pipe = RollingPipeline(gh, counting_embedder, newest_sha=shas[50], oldest_sha=shas[249], embedder_name="hashing")
    windows = pipe._chronological_windows(100)
    assert [len(w) for w in windows] == [100, 100]
    assert windows[0][0] == shas[249] and windows[-1][-1] == shas[50]


@pytest.mark.parametrize("bad", [0, -5])
def test_invalid_window_size_raises(synth_repo, counting_embedder, bad):
    shas = synth_repo(50)
    with pytest.raises(ValueError):
        rolling(shas, counting_embedder)._chronological_windows(bad)


def test_tail_fraction_constant():
    assert 0 < MIN_TAIL_FRACTION < 1


# ---------------- living-document summarisation ----------------

def test_one_llm_call_per_window_and_prompts(synth_repo, counting_embedder, recording_llm):
    shas = synth_repo(230)
    out = rolling(shas, counting_embedder).summarize(RollingConfig("t", window_size=100, **CFG), llm_key="x")
    calls = recording_llm.calls
    assert len(out["windows"]) == len(calls) == 3
    assert calls[0]["prompt_file"] == "analyzer_prompt.md"            # window 1 writes the first draft
    assert all(c["prompt_file"] == "rolling_update_prompt.md" for c in calls[1:])  # later windows update it


def test_living_document_is_carried_forward(synth_repo, counting_embedder, recording_llm):
    shas = synth_repo(230)
    out = rolling(shas, counting_embedder).summarize(RollingConfig("t", window_size=100, **CFG), llm_key="x")
    calls = recording_llm.calls
    for prev, cur in zip(calls, calls[1:]):
        assert prev["output"] in cur["input"], "window i's prompt must contain window i-1's document"
    assert "Current Living Document (after window 2 of 3)" in calls[2]["input"]
    assert out["response"] == calls[-1]["output"]
    assert [w["living_doc"] for w in out["windows"]] == [c["output"] for c in calls]


def test_each_window_only_sees_its_own_commits(synth_repo, counting_embedder, recording_llm):
    shas = synth_repo(230)
    pipe = rolling(shas, counting_embedder)
    windows = pipe._chronological_windows(100)
    pipe.summarize(RollingConfig("t", window_size=100, **CFG), llm_key="x")
    import re
    for window, call in zip(windows, recording_llm.calls):
        shown = set(re.findall(r"Commit: ([0-9a-f]{40})", call["input"]))
        assert shown and shown <= set(window), "a window's context may only contain commits from that window"


def test_context_per_call_is_bounded(synth_repo, counting_embedder, recording_llm):
    """The point of the rolling window: context per call depends on the window, not the repo size."""
    sizes = {}
    for n in (200, 600):
        recording_llm.calls = []
        shas = synth_repo(n)
        rolling(shas, counting_embedder).summarize(RollingConfig("t", window_size=100, **CFG), llm_key="x")
        sizes[n] = max(len(c["input"]) for c in recording_llm.calls)
    assert sizes[600] < 1.5 * sizes[200], sizes


def test_retrieved_shas_are_unique_and_inside_range(synth_repo, counting_embedder, recording_llm):
    shas = synth_repo(230)
    out = rolling(shas, counting_embedder).summarize(RollingConfig("t", window_size=100, **CFG), llm_key="x")
    got = out["retrieved_shas"]
    assert len(got) == len(set(got))
    assert set(got) <= {s[:7] for s in shas}
    per_window = [s for w in out["windows"] for s in w["retrieved_shas"]]
    assert set(got) == set(per_window)


def test_forced_first_and_last_commit_of_every_window(synth_repo, counting_embedder, recording_llm):
    shas = synth_repo(230)
    pipe = rolling(shas, counting_embedder)
    windows = pipe._chronological_windows(100)
    out = pipe.summarize(RollingConfig("t", window_size=100, **CFG), llm_key="x")
    for w, snap in zip(windows, out["windows"]):
        assert w[0][:7] in snap["retrieved_shas"] and w[-1][:7] in snap["retrieved_shas"]
        assert snap["window_range"] == [w[0][:7], w[-1][:7]]


def test_single_window_matches_single_pass_pipeline(synth_repo, counting_embedder, recording_llm):
    """With one window the rolling pipeline must behave exactly like CP4Pipeline.summarize."""
    shas = synth_repo(80)
    cfg = RollingConfig("t", window_size=100, **CFG)
    out = rolling(shas, counting_embedder).summarize(cfg, llm_key="x")
    rolling_input = recording_llm.calls[0]["input"]
    recording_llm.calls = []
    single = CP4Pipeline(GitHubAPI("synth", "synthrepo"), counting_embedder, shas[0], shas[-1], embedder_name="hashing")
    single_out = single.summarize(RetrievalConfig("t", **CFG), llm_key="x")
    assert len(out["windows"]) == 1
    assert recording_llm.calls[0]["input"] == rolling_input
    assert sorted(out["retrieved_shas"]) == sorted(single_out["retrieved_shas"])


def test_progress_callback(synth_repo, counting_embedder, recording_llm):
    shas = synth_repo(230)
    seen = []
    rolling(shas, counting_embedder).summarize(RollingConfig("t", window_size=100, **CFG), llm_key="x",
                                               on_window_done=lambda i, n, snap: seen.append((i, n, snap["window_idx"])))
    assert seen == [(1, 3, 1), (2, 3, 2), (3, 3, 3)]


def test_filter_v2_reaches_every_window(synth_repo, counting_embedder, recording_llm):
    shas = synth_repo(230)
    raw = {s: json.load(open(f"github_cache/synthrepo_commit_{s}.json")) for s in shas}
    docs = {s[:7] for s, c in raw.items() if c["files"][0]["filename"].startswith("docs/")}
    v1 = rolling(shas, counting_embedder).summarize(RollingConfig("t", window_size=100, **CFG), llm_key="x")
    v2 = rolling(shas, counting_embedder, filter_version="v2").summarize(
        RollingConfig("t", window_size=100, **CFG), llm_key="x")
    assert sum(w["kept_commits"] for w in v2["windows"]) < sum(w["kept_commits"] for w in v1["windows"])
    # a docs-only commit can still appear if it is a window's forced first/last commit
    forced = {s for w in v2["windows"] for s in w["window_range"]}
    assert not (set(v2["retrieved_shas"]) & docs) - forced


# ---------------- caching ----------------

def test_windows_share_embeddings_with_single_pass(synth_repo, counting_embedder, recording_llm):
    """Rolling windows and the single-pass index embed the same commit text: each commit is
    embedded once, whichever runs first."""
    shas = synth_repo(230)
    rolling(shas, counting_embedder).summarize(RollingConfig("t", window_size=100, **CFG), llm_key="x")
    first = counting_embedder.counter["texts"]
    single = CP4Pipeline(GitHubAPI("synth", "synthrepo"), counting_embedder, shas[0], shas[-1], embedder_name="hashing")
    single.retrieve(RetrievalConfig("t", **CFG))
    assert counting_embedder.counter["texts"] == first, "single pass should reuse the window embeddings"
    rolling(shas, counting_embedder).summarize(RollingConfig("t", window_size=100, **CFG), llm_key="x")
    assert counting_embedder.counter["texts"] == first, "a second rolling run should embed nothing new"


def test_window_indexes_do_not_collide_on_disk(synth_repo, counting_embedder, recording_llm, workdir):
    shas = synth_repo(230)
    rolling(shas, counting_embedder).summarize(RollingConfig("t", window_size=100, **CFG), llm_key="x")
    indexes = sorted(p.name for p in (workdir / "faiss_cache").glob("*_flat.faiss"))
    assert len(indexes) == 3, indexes


def test_legacy_per_store_embedding_cache_is_reused(synth_repo, counting_embedder, workdir):
    """Embeddings cached before Checkpoint 6 (one file per store) must not be recomputed."""
    import numpy as np
    shas = synth_repo(60)
    pipe = CP4Pipeline(GitHubAPI("synth", "synthrepo"), counting_embedder, shas[0], shas[-1], embedder_name="hashing")
    pipe.retrieve(RetrievalConfig("t", **CFG))
    fc = workdir / "faiss_cache"
    shared = "synthrepo_emb_hashing_per_commit"
    legacy = "synthrepo_cp4_hashing_per_commit_filtered"
    (fc / f"{shared}_embeddings.npy").rename(fc / f"{legacy}_embeddings.npy")
    (fc / f"{shared}_embedding_keys.json").rename(fc / f"{legacy}_embedding_keys.json")
    before = counting_embedder.counter["texts"]
    CP4Pipeline(GitHubAPI("synth", "synthrepo"), counting_embedder, shas[0], shas[-1],
                embedder_name="hashing").retrieve(RetrievalConfig("t", **CFG))
    assert counting_embedder.counter["texts"] == before, "legacy cache should cover every commit"
    assert (fc / f"{shared}_embeddings.npy").exists(), "the shared cache is written for next time"
