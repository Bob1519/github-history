# Linux environment check (Checkpoint 6)

Date: 2026-12-12. Machine: Linux x86_64 (cloud workspace, 8 GB RAM, no GPU).

## What was tested

1. `environment.yml` as committed after 1b98246 ("Edited environment.yml to fix linux env"), plus
   scikit-learn, matplotlib and pytest (needed by the CP6 tests, plots and bag-of-words embedder).
2. Every package in it was installed into a clean Python 3.12.13 environment with the same version
   constraints (faiss-cpu from PyPI instead of conda-forge, see below), then the project was installed
   with `pip install --no-build-isolation --no-deps -e .` exactly as in the README.
3. In that environment: the unit suite (`python -m pytest`, 44 passed, see unit_tests.log) and a
   Streamlit AppTest of app.py (sidebar renders, Rolling Window Mode shows the "Commits per Window"
   input, filter v2 checkbox works, Tab 1 loads pallets/flask 3.0.3 -> 3.1.0: 118 commits, 64 kept with
   filter v2), with no exceptions.

Resolved versions: faiss==1.16.1 numpy==1.26.4 scipy==1.13.1 pyarrow==17.0.0 sklearn==1.10.0 torch==2.15.0+cu132 sentence_transformers==6.3.0 streamlit==1.68.0 pandas==2.3.3 openai==3.27.0

## What could not be tested here

`conda env create -f environment.yml` itself: the conda-forge solve (micromamba 2.3.3) was killed by
the 8 GB memory limit of the workspace while loading the conda-forge index, and the `defaults`
channel is not reachable from it. The conda step therefore still needs one run on a Linux machine.

## README fix

The README and report used `conda create -f environment.yml` / `conda create --file environment.yml`.
`conda create --file` expects a plain package list, not a YAML environment file. The correct command is
`conda env create -f environment.yml`.
