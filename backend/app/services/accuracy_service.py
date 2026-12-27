import asyncio
import re
from typing import List
import httpx
from sentence_transformers import SentenceTransformer, util
from ..config import settings

_model = None

def _get_model():
    global _model
    if _model is None:
        _model = SentenceTransformer(settings.EMBEDDING_MODEL)
    return _model


async def _duckduckgo_search(query: str, max_results: int) -> List[str]:
    # Simple HTML scrape of DuckDuckGo lite
    url = f"https://duckduckgo.com/html/?q={query}"
    snippets: List[str] = []
    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.get(url)
        r.raise_for_status()
        text = r.text
    # Extract snippets naively
    for m in re.finditer(r'<a[^>]+class="result__a"[^>]*>(.*?)</a>.*?<a[^>]+class="result__snippet"[^>]*>(.*?)</a>', text, re.S):
        title = re.sub(r"<.*?>", " ", m.group(1))
        snippet = re.sub(r"<.*?>", " ", m.group(2))
        snippets.append((title + " - " + snippet).strip())
        if len(snippets) >= max_results:
            break
    # Fallback: remove tags
    if not snippets:
        for m in re.finditer(r"result__snippet\">(.*?)<", text):
            snippets.append(re.sub(r"<.*?>", " ", m.group(1)))
            if len(snippets) >= max_results:
                break
    return snippets


async def estimate_accuracy(question: str, answer: str) -> float:
    # Compare embedding of answer against search snippets
    sources = await _duckduckgo_search(question, settings.MAX_SEARCH_RESULTS)
    if not sources:
        return 0.0
    model = _get_model()
    a_emb = model.encode([answer], convert_to_tensor=True, normalize_embeddings=True)
    s_embs = model.encode(sources, convert_to_tensor=True, normalize_embeddings=True)
    sims = util.cos_sim(a_emb, s_embs).cpu().numpy()[0]
    score = float(sims.max())
    return round(score * 100.0, 2)
