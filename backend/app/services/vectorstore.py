from __future__ import annotations

import uuid
from typing import Any, Mapping, List, cast

from qdrant_client import QdrantClient
from qdrant_client.http.models import (
    Distance,
    VectorParams,
    Batch,             # HTTP models' Batch satisfies Qdrant "Points" type
    Filter,
    FieldCondition,
    MatchValue,
    ExtendedPointId,   # Union type accepted for point IDs (int | str)
)

from ..config import settings
from .embeddings import embed_texts

_client: QdrantClient | None = None
_collection = "oriel_chunks"
_vector_size: int | None = None


def get_client() -> QdrantClient:
    global _client
    if _client is None:
        _client = QdrantClient(
            url=settings.QDRANT_URL,
            api_key=settings.QDRANT_API_KEY or None,
            timeout=180,
        )
    return _client


def _to_point_id_str(chunk_id: str) -> str:
    """
    Deterministically derive a UUIDv5 *string* from chunk_id.
    Qdrant accepts unsigned integers or UUIDs (as strings).
    """
    return str(uuid.uuid5(uuid.NAMESPACE_URL, chunk_id))


def ensure_collection(vector_size: int) -> None:
    """
    Ensure collection exists. If it exists with a different vector size, Qdrant will 400 on upsert.
    You can optionally recreate the collection out-of-band or version the name to include the dim.
    """
    client = get_client()
    try:
        client.get_collection(collection_name=_collection)
        # NOTE: We don't introspect dim here to avoid brittle stub parsing.
        # If you switch embedding dims, consider migrating to a versioned collection name (e.g., f"{_collection}_{vector_size}").
        return
    except Exception:
        client.create_collection(
            collection_name=_collection,
            vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
        )


def upsert_chunks(video_id: str, chunks: List[dict[str, Any]]) -> None:
    """
    Embed and upsert a batch of chunks for a given video into Qdrant.
    Uses deterministic UUIDv5 *string* IDs derived from chunk_id (server-accepted),
    while preserving the original chunk_id in payload for UI use.
    """
    global _vector_size

    if not chunks:
        return

    texts: List[str] = [str(c["text"]) for c in chunks]
    vectors: List[List[float]] = embed_texts(texts)
    if not vectors:
        return

    if _vector_size is None:
        _vector_size = len(vectors[0])
        ensure_collection(_vector_size)

    # Build ids as a List[ExtendedPointId] and append string UUIDs (satisfies Pylance + server)
    ids: List[ExtendedPointId] = []
    for c in chunks:
        ids.append(_to_point_id_str(str(c["chunk_id"])))

    payloads: List[dict[str, Any]] = []
    for c in chunks:
        payloads.append(
            {
                # Keep original id for UI/citations
                "chunk_id": c["chunk_id"],
                "video_id": video_id,
                "source": c["source"],
                "start": c["start"],
                "end": c["end"],
                "text": c["text"],
            }
        )

    client = get_client()
    client.upsert(
        collection_name=_collection,
        points=Batch(ids=ids, vectors=vectors, payloads=payloads),
    )


def search(query: str, top_k: int = 5, video_id: str | None = None) -> List[dict[str, Any]]:
    """
    Vector search over chunks. Returns a list of dicts with chunk metadata.
    Guards against missing payloads and prefers the original chunk_id stored in payload.
    """
    qvec_list = embed_texts([query])
    if not qvec_list:
        return []
    qvec = qvec_list[0]

    client = get_client()
    flt = None
    if video_id:
        flt = Filter(must=[FieldCondition(key="video_id", match=MatchValue(value=video_id))])

    res = client.search(
        collection_name=_collection,
        query_vector=qvec,
        limit=top_k,
        query_filter=flt,
        with_payload=True,
    )

    out: List[dict[str, Any]] = []
    for r in res:
        payload: Mapping[str, Any] = cast(Mapping[str, Any], (getattr(r, "payload", None) or {}))
        if not payload:
            continue

        out.append(
            {
                "chunk_id": payload.get("chunk_id") or str(getattr(r, "id", "")),
                "score": float(getattr(r, "score", 0.0)),
                "video_id": payload.get("video_id"),
                "source": payload.get("source"),
                "start": payload.get("start"),
                "end": payload.get("end"),
                "text": payload.get("text"),
            }
        )

    return out
