from typing import List
from ..config import settings
from openai import OpenAI

_openai_client = None

def _get_openai():
    global _openai_client
    if _openai_client is None:
        try:
            _openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)
        except TypeError as e:
            msg = str(e)
            if "unexpected keyword argument 'proxies'" in msg:
                raise RuntimeError(
                    "OpenAI client failed due to httpx incompatibility. "
                    "Pin httpx==0.27.2 (or upgrade openai to a version compatible with httpx>=0.28)."
                )
            raise
    return _openai_client


def embed_texts(texts: List[str]) -> List[List[float]]:
    provider = settings.EMBEDDING_PROVIDER.lower()
    if provider == "openai":
        client = _get_openai()
        resp = client.embeddings.create(
            model=settings.EMBEDDING_MODEL,
            input=texts
        )
        return [d.embedding for d in resp.data]
    else:
        raise NotImplementedError(f"Embedding provider '{provider}' not implemented")
