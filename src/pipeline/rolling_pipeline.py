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


@dataclass
class RollingConfig(RetrievalConfig):
    window_size: int = DEFAULT_WINDOW_SIZE
    update_prompt_file: Path = DEFAULT_UPDATE_PROMPT


class RollingPipeline:
    """Chronological rolling-window wrapper that runs CP4Pipeline per window."""

    def __init__(
        self,
        github: GitHubAPI,
        embed_fn: Callable,
        newest_sha: str,
        oldest_sha: str,
        embedder_name: str = "bge-m3",
    ):
        self.github = github
        self.embed_fn = embed_fn
        self.newest_sha = newest_sha
        self.oldest_sha = oldest_sha
        self.embedder_name = embedder_name

    def _chronological_windows(self, window_size: int) -> List[List[str]]:
        if window_size <= 0:
            raise ValueError("window_size must be positive")
        all_shas = self.github.fetch_all_commit_shas()
        start, end = all_shas.index(self.newest_sha), all_shas.index(self.oldest_sha)
        range_shas = all_shas[start : end + 1]  # newest first
        oldest_to_newest = list(reversed(range_shas))
        return [
            oldest_to_newest[i : i + window_size]
            for i in range(0, len(oldest_to_newest), window_size)
        ]

    def summarize(
        self,
        config: RollingConfig,
        llm_key: str,
        on_window_done: Optional[Callable[[int, int, Dict], None]] = None,
    ) -> Dict:
        """Run CP4Pipeline per window and iteratively update the Living Document."""
        from llm_api.llm_client import LLMClient

        windows = self._chronological_windows(config.window_size)
        total_windows = len(windows)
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

        for idx, window_shas in enumerate(windows, start=1):
            w_oldest, w_newest = window_shas[0], window_shas[-1]
            # Give each window its own FAISS cache key so windows don't collide on disk.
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
            )
            shas = pipe.retrieve(config)
            window_ctx = pipe.build_context(config, shas)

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
            "windows": window_snapshots,
        }
