"""Shared fixtures for the offline unit tests (run with: python -m pytest).

The tests never touch the network: a synthetic repository is written into a temporary
github_cache/ in exactly the format GitHubAPI caches real API responses, so the real GitHubAPI,
noise filter, chunker, FAISS store and pipelines all run unchanged. The OpenAI client is replaced
by a recorder, and embeddings come from the bag-of-words 'hashing' embedder.
"""
import base64
import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

REPO = "synthrepo"
def sha_for(i: int) -> str:
    """Realistic 40-hex SHA whose 7-char prefix is unique, like real git SHAs."""
    return hashlib.sha1(f"synthrepo-{i}".encode()).hexdigest()


TOPICS = ["parser", "cache", "cli", "network", "logging", "config", "scheduler", "storage"]


def make_commit(i: int, kind: str = "code") -> dict:
    """Commit number i of the synthetic history. kind: code | merge | docs | deps | ci."""
    sha = sha_for(i)
    topic = TOPICS[i % len(TOPICS)]
    files = {
        "code": [{"filename": f"pkg/{topic}.py", "additions": 20, "deletions": 3,
                  "patch": f"@@ -1,3 +1,20 @@\n+def {topic}_feature_{i}():\n+    return {i}"}],
        "merge": [{"filename": f"pkg/{topic}.py", "additions": 20, "deletions": 3,
                   "patch": f"@@ -1 +1 @@\n+merged {i}"}],
        "docs": [{"filename": f"docs/zh/docs/{topic}.md", "additions": 40, "deletions": 0,
                  "patch": f"@@ -0,0 +1,40 @@\n+translation {i}"}],
        "deps": [{"filename": "requirements-tests.txt", "additions": 1, "deletions": 1,
                  "patch": "@@ -1 +1 @@\n-mypy==1.4.0\n+mypy==1.4.1"}],
        "ci": [{"filename": ".github/workflows/test.yml", "additions": 2, "deletions": 2,
                "patch": "@@ -1 +1 @@\n+python-version: '3.12'"}],
    }[kind]
    message = {
        "code": f"Add {topic} feature number {i}",
        "merge": f"Merge pull request #{i} from someone/{topic}",
        "docs": f"Translate {topic} docs to Chinese ({i})",
        "deps": f"Bump mypy ({i})",
        "ci": f"Test on Python 3.12 in CI ({i})",
    }[kind]
    parents = [{"sha": sha_for(i - 1)}] + ([{"sha": sha_for(i + 10_000)}] if kind == "merge" else [])
    return {"sha": sha, "parents": parents,
            "commit": {"message": message, "author": {"name": "dev", "date": f"2024-01-01T00:00:{i % 60:02d}Z"}},
            "files": files}


def kind_for(i: int) -> str:
    """Deterministic mix: mostly code, with merges, docs, dependency and CI commits sprinkled in."""
    if i % 10 == 3:
        return "merge"
    if i % 10 == 6:
        return "docs"
    if i % 25 == 12:
        return "deps"
    if i % 25 == 19:
        return "ci"
    return "code"


def write_repo(cache: Path, n: int) -> list:
    """Write n commits (index 0 = oldest) and return the SHA list newest first, like the API."""
    cache.mkdir(parents=True, exist_ok=True)
    commits = [make_commit(i, kind_for(i)) for i in range(n)]
    for c in commits:
        (cache / f"{REPO}_commit_{c['sha']}.json").write_text(json.dumps(c))
        readme = f"# synthrepo\nState of the project at commit {c['sha'][:7]}."
        (cache / f"{REPO}_file_README.md_{c['sha']}.json").write_text(
            json.dumps({"encoding": "base64", "content": base64.b64encode(readme.encode()).decode()}))
    newest_first = [c["sha"] for c in reversed(commits)]
    (cache / f"{REPO}_all_shas.json").write_text(json.dumps(newest_first))
    return newest_first


class RecordingLLM:
    """Stands in for llm_api.llm_client.LLMClient. Every instance appends its calls to one shared
    log; the 'document' it returns names the commits it was shown, so tests can follow how
    information flows from window to window."""
    calls: list = []

    def __init__(self, api_key=None, generation_model="gpt-4o-mini", prompt_file=None, **_):
        self.prompt_file = Path(prompt_file).name if prompt_file else None

    def generate_content(self, prompt: str) -> str:
        import re
        n = len(RecordingLLM.calls) + 1
        seen = sorted(set(re.findall(r"Commit: ([0-9a-f]{40})", prompt)))
        carried = re.findall(r"DOC#\d+", prompt)
        doc = f"DOC#{n} built on {carried[:1] or ['nothing']} covering {[s[-4:] for s in seen]}"
        RecordingLLM.calls.append({"prompt_file": self.prompt_file, "input": prompt, "output": doc})
        return doc


@pytest.fixture
def workdir(tmp_path, monkeypatch):
    """Run inside a temp dir (github_cache/ and faiss_cache/ land there) with the network disabled."""
    monkeypatch.chdir(tmp_path)

    def no_network(*a, **k):
        raise AssertionError("unit tests must not call the network")
    import requests
    monkeypatch.setattr(requests, "get", no_network)
    return tmp_path


@pytest.fixture
def synth_repo(workdir):
    """A 230-commit synthetic repository; returns a factory so tests can pick another size."""
    def build(n: int = 230):
        return write_repo(workdir / "github_cache", n)
    return build


@pytest.fixture
def recording_llm(monkeypatch):
    import llm_api.llm_client as lc
    RecordingLLM.calls = []
    monkeypatch.setattr(lc, "LLMClient", RecordingLLM)
    return RecordingLLM


@pytest.fixture
def counting_embedder():
    """The hashing embedder, wrapped to count how many commit texts were embedded
    (search queries are embedded too, but are not counted)."""
    from cp4_common import make_embedder
    base = make_embedder("hashing")
    counter = {"texts": 0, "calls": 0}

    def embed(texts):
        counter["texts"] += sum(t.startswith("Commit: ") for t in texts)
        counter["calls"] += 1
        return base(texts)
    embed.counter = counter
    return embed
