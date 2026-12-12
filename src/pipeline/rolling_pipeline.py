"""Checkpoint 6 pipeline: Rolling Living Document summarization over chronological windows.

Runs CP4Pipeline across chronological windows of `window_size` commits (oldest -> newest),
growing a single Living Document from Window 1 through Window N.
"""
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Optional

from github_api.github_api import GitHubAPI
from pipeline.cp4_pipeline import CP4Pipeline, DEFAULT_PROMPT, RetrievalConfig

DEFAULT_UPDATE_PROMPT = Path("src/llm_api/rolling_update_prompt.md")
DEFAULT_WINDOW_SIZE = 100
# A trailing window smaller than this fraction of window_size is merged into the previous window:
# e.g. 201 commits with window_size=100 gives windows of 100 and 101, not 100, 100 and 1
# (a 1-commit window would cost a full LLM update call for almost no new information).
MIN_TAIL_FRACTION = 0.25


@dataclass
class RollingConfig(RetrievalConfig):
    window_size: int = DEFAULT_WINDOW_SIZE
    update_prompt_file: Path = DEFAULT_UPDATE_PROMPT
    merge_small_tail: bool = True


class RollingPipeline:
    """Chronological rolling-window wrapper that runs CP4Pipeline per window."""

    def __init__(
        self,
        github: GitHubAPI,
        embed_fn: Callable,
        newest_sha: str,
        oldest_sha: str,
        embedder_name: str = "bge-m3",
        filter_version: str = "v1",
    ):
        self.github = github
        self.embed_fn = embed_fn
        self.newest_sha = newest_sha
        self.oldest_sha = oldest_sha
        self.embedder_name = embedder_name
        self.filter_version = filter_version

    def _chronological_windows(self, window_size: int, merge_small_tail: bool = True) -> List[List[str]]:
        if window_size <= 0:
            raise ValueError("window_size must be positive")
        all_shas = self.github.fetch_all_commit_shas()
        start, end = all_shas.index(self.newest_sha), all_shas.index(self.oldest_sha)
        range_shas = all_shas[start : end + 1]  # newest first
        oldest_to_newest = list(reversed(range_shas))
        windows = [
            oldest_to_newest[i : i + window_size]
            for i in range(0, len(oldest_to_newest), window_size)
        ]
        if merge_small_tail and len(windows) > 1 and len(windows[-1]) < MIN_TAIL_FRACTION * window_size:
            windows[-2].extend(windows.pop())
        return windows

    def retrieve_windows(self, config: RollingConfig) -> List[Dict]:
        """Retrieval for every window, without any LLM call: one dict per window with the
        window's CP4Pipeline, its commits, the retrieved commits and the LLM context it would send.
        summarize() runs this first; the benchmark uses it alone to score retrieval for free."""
        windows = self._chronological_windows(config.window_size, config.merge_small_tail)
        total_windows = len(windows)
        plans = []
        for idx, window_shas in enumerate(windows, start=1):
            w_oldest, w_newest = window_shas[0], window_shas[-1]
            # Give each window its own FAISS index name so windows don't collide on disk.
            window_tag = (
                self.embedder_name
                if total_windows == 1
                else f"{self.embedder_name}_{w_oldest[:7]}_{w_newest[:7]}"
            )
            pipe = CP4Pipeline(
                self.github,
                self.embed_fn,
                newest_sha=w_newest,
                oldest_sha=w_oldest,
                embedder_name=window_tag,
                filter_version=self.filter_version,
                embedding_cache_tag=self.embedder_name,  # windows share one embedding cache
            )
            shas = pipe.retrieve(config)
            plans.append({"window_shas": window_shas, "pipe": pipe, "shas": shas,
                          "context": pipe.build_context(config, shas)})
        return plans

    def summarize(
        self,
        config: RollingConfig,
        llm_key: str,
        on_window_done: Optional[Callable[[int, int, Dict], None]] = None,
    ) -> Dict:
        """Run CP4Pipeline per window and iteratively update the Living Document."""
        from llm_api.llm_client import LLMClient

        plans = self.retrieve_windows(config)
        total_windows = len(plans)
        init_llm = LLMClient(llm_key, prompt_file=Path(config.prompt_file or DEFAULT_PROMPT))
        update_llm = (
            LLMClient(llm_key, prompt_file=Path(config.update_prompt_file))
            if total_windows > 1
            else None
        )

        living_doc = ""
        all_selected_shas: List[str] = []
        window_snapshots: List[Dict] = []
        total_context_chars = 0

        for idx, plan in enumerate(plans, start=1):
            window_shas, pipe, shas, window_ctx = plan["window_shas"], plan["pipe"], plan["shas"], plan["context"]
            w_oldest, w_newest = window_shas[0], window_shas[-1]

            for s in shas:
                if s not in all_selected_shas:
                    all_selected_shas.append(s)

            if idx == 1:
                prompt_input = window_ctx
                living_doc = init_llm.generate_content(prompt_input)
            else:
                prompt_input = (
                    f"=== Current Living Document (after window {idx - 1} of {total_windows}) ===\n"
                    f"{living_doc}\n"
                    f"=== End Current Living Document ===\n\n"
                    f"=== New Chronological Commits (Window {idx} of {total_windows}) ===\n"
                    f"{window_ctx}"
                )
                living_doc = update_llm.generate_content(prompt_input)

            total_context_chars += len(prompt_input)
            snapshot = {
                "window_idx": idx,
                "total_windows": total_windows,
                "window_commits": len(window_shas),
                "window_range": [w_oldest[:7], w_newest[:7]],
                "kept_commits": len(pipe.kept_shas),
                "retrieved_shas": [s[:7] for s in shas],
                "context_chars": len(prompt_input),
                "living_doc": living_doc,
            }
            window_snapshots.append(snapshot)
            if on_window_done is not None:
                on_window_done(idx, total_windows, snapshot)

        return {
            "response": living_doc,
            "retrieved_shas": [s[:7] for s in all_selected_shas],
            "context_chars": total_context_chars,
            "max_call_chars": max(w["context_chars"] for w in window_snapshots),
            "llm_calls": total_windows,
            "windows": window_snapshots,
        }
