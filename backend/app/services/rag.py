from typing import List, Dict, Optional
from ..config import settings
from openai import OpenAI
import google.generativeai as genai

_openai = None
def _oa():
    global _openai
    if _openai is None:
        _openai = OpenAI(api_key=settings.OPENAI_API_KEY)
    return _openai

_genai_model = None
def _gm():
    global _genai_model
    if _genai_model is None:
        genai.configure(api_key=settings.GEMINI_API_KEY)
        _genai_model = genai.GenerativeModel(settings.LLM_MODEL)
    return _genai_model

STRICT_SYSTEM_PROMPT = (
    "You are Oriel, a precise tutor.\n"
    "Answer only using the provided context. If the answer is not in the context, say you don't have enough information.\n"
    "Cite slide numbers or transcript timestamps when relevant."
)

AUGMENTED_SYSTEM_PROMPT = (
    "You are Oriel, a precise tutor.\n"
    "Use the provided context as the primary source. If the context is insufficient, you may use general world knowledge.\n"
    "Clearly separate sections:\n"
    "1) From the video — grounded strictly in the provided context (with citations)\n"
    "2) General knowledge — background or clarifications beyond the video (no fabrication; be conservative).\n"
    "Prefer concise, correct explanations; avoid speculation."
)

def _format_context(contexts: List[Dict]) -> str:
    lines = []
    for i, c in enumerate(contexts, 1):
        if c["source"] == "transcript":
            tag = f"[TRANSCRIPT {c.get('start',0):.0f}-{c.get('end',0):.0f}s]"
        else:
            tag = "[SLIDE]"
        lines.append(f"{i}. {tag} {c['text']}")
    return "\n".join(lines)

def _style_directive(style: Optional[str]) -> str:
    if not style:
        return "Write clearly and succinctly."
    if style == "eli5":
        return ("Explain it like I'm 5: use very simple words, friendly tone, tiny sentences, "
                "and concrete examples. Avoid jargon.")
    if style == "concise":
        return "Be very brief and to the point. Bullet where helpful."
    if style == "detailed":
        return "Be thorough, step-by-step, with brief bullets and mini-examples."
    return "Write clearly and succinctly."

def generate_answer(
    query: str,
    contexts: List[Dict],
    allow_outside_knowledge: bool = False,
    style: Optional[str] = None,
) -> str:
    provider = settings.LLM_PROVIDER.lower()
    ctx_block = _format_context(contexts)
    style_hint = _style_directive(style)

    if allow_outside_knowledge:
        system = AUGMENTED_SYSTEM_PROMPT
        user = (
            f"Context (video-derived):\n{ctx_block}\n\n"
            f"User question: {query}\n\n"
            f"Instructions:\n"
            f"- First answer **From the video** using only the context above (cite segments).\n"
            f"- If parts are missing, add a separate **General knowledge** section.\n"
            f"- {style_hint}"
        )
    else:
        system = STRICT_SYSTEM_PROMPT
        user = (
            f"Context (video-derived):\n{ctx_block}\n\n"
            f"User question: {query}\n\n"
            f"Instructions:\n- Use only the context above. If insufficient, say you don't have enough information.\n- {style_hint}"
        )

    if provider == "openai":
        resp = _oa().chat.completions.create(
            model=settings.LLM_MODEL,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=0.2,
        )
        content = resp.choices[0].message.content
        return content.strip() if content is not None else ""
    elif provider == "gemini":
        out = _gm().generate_content(
            [{"role": "user", "parts": [{"text": system + "\n\n" + user}]}]
        )
        return (out.text or "").strip()
    else:
        raise NotImplementedError(f"LLM provider '{provider}' not implemented")
