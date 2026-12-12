"""Shared setup for the Checkpoint 4 scripts (run them from the repo root)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))  # new CP4 packages work even without re-running pip install -e .

NEWEST_SHA = "d6ad58fe5ef7b1e838d8078963d9e890e32f3985"  # v3.1.4
OLDEST_SHA = "4d7aac956b414dd396ac807a8b19f30be15711ee"  # v2.0.0
OUT_DIR = ROOT / "tests" / "test_output" / "cp4"


# Sentence-transformer embedders compared in Checkpoint 6 (all download once from Hugging Face).
ST_MODELS = {
    "bge-m3": ("BAAI/bge-m3", 8),                                 # 568M params, 8,192 tokens (CP3-CP5 default)
    "bge-small": ("BAAI/bge-small-en-v1.5", 32),                  # 33M params, 512 tokens
    "minilm": ("sentence-transformers/all-MiniLM-L6-v2", 32),     # 22M params, 256 tokens
}
EMBEDDERS = list(ST_MODELS) + ["hashing"]


def embedder_tag(name: str, max_seq_length: int = None) -> str:
    """Name used in cache files. Truncated embeddings differ from full-length ones, so the
    token cap is part of the name and the two never share a cache."""
    return f"{name}-{max_seq_length}" if max_seq_length else name


def make_embedder(name: str, max_seq_length: int = None):
    """Sentence-transformer embedders from ST_MODELS, or 'hashing': a bag-of-words (unigram +
    bigram) vector with no learned semantics. 'hashing' needs no download, so it doubles as the
    offline smoke-test embedder and, from Checkpoint 6, as the lexical baseline the neural models
    are compared against."""
    if name in ST_MODELS:
        from sentence_transformers import SentenceTransformer
        model_id, batch_size = ST_MODELS[name]
        try:
            model = SentenceTransformer(model_id, local_files_only=True)
        except Exception:  # not downloaded yet: fetch it once into the Hugging Face cache
            model = SentenceTransformer(model_id)
        if max_seq_length:  # bge-m3 accepts 8,192 tokens; very long commits make CPU batches crawl
            model.max_seq_length = max_seq_length
        return lambda texts: model.encode(texts, batch_size=batch_size, normalize_embeddings=True,
                                          show_progress_bar=len(texts) > 50).tolist()
    if name == "hashing":
        from sklearn.feature_extraction.text import HashingVectorizer
        vec = HashingVectorizer(n_features=4096, alternate_sign=False, ngram_range=(1, 2), stop_words="english")
        return lambda texts: vec.transform(texts).toarray().tolist()
    raise ValueError(name)
