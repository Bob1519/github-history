"""Unit tests for the noise filter, including the Checkpoint 6 'v2' rules."""
import json

import pytest

from conftest import make_commit
from filtering.noise_filter import FILTER_RULES, RULES, RULES_V2, filter_commits


def reasons(commits, version):
    _, dropped = filter_commits(commits, rules=FILTER_RULES[version])
    return {d["sha"]: d["reason"] for d in dropped}


def with_files(*names, message="Change things"):
    c = make_commit(7)
    c["commit"]["message"] = message
    c["files"] = [{"filename": n, "additions": 30, "deletions": 2, "patch": "@@ -1 +1 @@\n+x"} for n in names]
    return c


def test_default_is_v1_and_unchanged():
    assert FILTER_RULES["v1"] is RULES
    commits = [make_commit(i, k) for i, k in enumerate(["code", "merge", "docs", "deps", "ci"])]
    assert reasons(commits, "v1") == {make_commit(1)["sha"][:7]: "merge commit (content already in branch commits)"}
    kept_default, _ = filter_commits(commits)
    kept_v1, _ = filter_commits(commits, rules=RULES)
    assert [c["sha"] for c in kept_default] == [c["sha"] for c in kept_v1]


def test_v2_drops_docs_and_dependency_pins_but_not_ci():
    commits = [make_commit(i, k) for i, k in enumerate(["code", "docs", "deps", "ci"])]
    r = reasons(commits, "v2")
    assert r[make_commit(1)["sha"][:7]] == "docs/translation files only"
    assert r[make_commit(2)["sha"][:7]] == "dependency pin files only"
    assert make_commit(3)["sha"][:7] not in r, "CI-only commits are kept (requests' PyPy support milestone is CI-only)"
    assert make_commit(0)["sha"][:7] not in r


@pytest.mark.parametrize("files", [
    ["docs/en/docs/tutorial.md"], ["docs/zh/mkdocs.yml", "docs/zh/docs/index.md"], ["README.md"],
    ["CHANGES.rst", "docs/changes.rst"], ["doc/source/conf.rst"],
])
def test_docs_only_variants_dropped(files):
    assert reasons([with_files(*files)], "v2"), files


@pytest.mark.parametrize("files", [
    ["fastapi/routing.py", "docs/en/docs/release-notes.md"],   # code + docs: keep
    ["src/flask/app.py", "CHANGES.rst"],
    ["pyproject.toml"],                                         # minimum-version changes are milestones
    ["requirements/build.txt", "setup.py"],
    ["docs_src/tutorial/main.py"],                              # example code is not docs/
    ["documentation_helpers.py"],
])
def test_mixed_or_code_commits_kept(files):
    assert not reasons([with_files(*files)], "v2"), files


def test_v2_never_drops_forced_commits():
    c = make_commit(1, "docs")
    kept, dropped = filter_commits([c], keep_shas=(c["sha"],), rules=RULES_V2)
    assert kept == [c] and not dropped


@pytest.mark.parametrize("labels", [
    "flask_303_310", "fastapi_099_103", "fastapi_095_103", "requests_2310_2320", "tqdm_200_314",
])
def test_label_files_are_well_formed(labels):
    from conftest import ROOT
    d = json.load(open(ROOT / "tests" / "test_ground_truth" / f"{labels}_retrieval_labels.json"))
    ids = [m["id"] for m in d["milestones"]]
    assert len(ids) == len(set(ids))
    for m in d["milestones"]:
        assert m["query"] and m["relevant"] and all(len(s) == 7 for s in m["relevant"])
