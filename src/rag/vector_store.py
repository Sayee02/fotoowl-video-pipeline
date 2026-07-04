"""
Local Chroma vector store seeded with two collections:
  - style_guides       (visual treatment per video style)
  - remotion_snippets  (Remotion API usage examples + common error fixes)

Uses a fully local, offline hashing-based embedding function (see
LocalHashingEmbeddingFunction below) instead of Chroma's default
sentence-transformers embedder, because that default requires downloading
an ONNX model from the model hub at first use -- a network dependency
this sandbox doesn't have a route to. Spec section 7 only requires the
vector store to "run locally without a cloud account," which this
satisfies; retrieval quality is lexical-overlap based rather than deep
semantic similarity, and is documented as a known limitation in the
README.
"""

from __future__ import annotations

import hashlib
import math
import os
import re
from functools import lru_cache

import chromadb
from chromadb.api.types import EmbeddingFunction

from .seed_data import REMOTION_SNIPPETS, STYLE_GUIDES

PERSIST_DIR = os.environ.get("FOTOOWL_CHROMA_DIR", "./.chroma")

_VECTOR_DIM = 256
_TOKEN_RE = re.compile(r"[a-zA-Z0-9]+")


class LocalHashingEmbeddingFunction(EmbeddingFunction):
    """Deterministic, offline bag-of-words hashing embedding function."""

    def __init__(self):
        pass

    def __call__(self, input):  # noqa: A002 - chroma's interface name
        return [self._embed(text) for text in input]

    def _embed(self, text: str) -> list[float]:
        vec = [0.0] * _VECTOR_DIM
        tokens = _TOKEN_RE.findall(text.lower())
        for tok in tokens:
            h = int(hashlib.md5(tok.encode()).hexdigest(), 16)
            idx = h % _VECTOR_DIM
            sign = 1.0 if (h // _VECTOR_DIM) % 2 == 0 else -1.0
            vec[idx] += sign
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]

    def is_legacy(self) -> bool:
        return False

    @staticmethod
    def name() -> str:
        return "local_hashing_embedding_function"

    def get_config(self) -> dict:
        return {}

    @staticmethod
    def build_from_config(config: dict) -> "LocalHashingEmbeddingFunction":
        return LocalHashingEmbeddingFunction()


@lru_cache(maxsize=1)
def get_client() -> chromadb.ClientAPI:
    return chromadb.PersistentClient(path=PERSIST_DIR)


@lru_cache(maxsize=1)
def _embedding_fn() -> LocalHashingEmbeddingFunction:
    return LocalHashingEmbeddingFunction()


def _get_or_create(name: str):
    client = get_client()
    return client.get_or_create_collection(name, embedding_function=_embedding_fn())


def seed_if_empty() -> None:
    style_col = _get_or_create("style_guides")
    if style_col.count() == 0:
        style_col.add(
            ids=[d["id"] for d in STYLE_GUIDES],
            documents=[d["text"] for d in STYLE_GUIDES],
            metadatas=[{"style": d["style"], "facet": d["facet"]} for d in STYLE_GUIDES],
        )

    snippet_col = _get_or_create("remotion_snippets")
    if snippet_col.count() == 0:
        snippet_col.add(
            ids=[d["id"] for d in REMOTION_SNIPPETS],
            documents=[d["text"] for d in REMOTION_SNIPPETS],
            metadatas=[{"topic": d["topic"]} for d in REMOTION_SNIPPETS],
        )


def retrieve_style_context(query: str, style: str, n_results: int = 4) -> list[str]:
    seed_if_empty()
    col = _get_or_create("style_guides")
    results = col.query(
        query_texts=[query],
        n_results=n_results,
        where={"style": style},
    )
    docs = results.get("documents", [[]])[0]
    return docs


def retrieve_remotion_context(query: str, n_results: int = 3) -> list[str]:
    seed_if_empty()
    col = _get_or_create("remotion_snippets")
    results = col.query(query_texts=[query], n_results=n_results)
    docs = results.get("documents", [[]])[0]
    return docs
