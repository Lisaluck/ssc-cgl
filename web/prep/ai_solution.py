"""Optional LLM explanations for questions missing a PDF solution."""
from __future__ import annotations

import json
import urllib.error
import urllib.request

from django.conf import settings

from .analysis import SUBJECT_LABELS


def _prompt_for(q) -> str:
    opts = []
    for k, val in (("A", q.opt_a), ("B", q.opt_b), ("C", q.opt_c), ("D", q.opt_d)):
        if val:
            opts.append(f"({k}) {val}")
    subject = SUBJECT_LABELS.get(q.subject, q.subject)
    ans = (q.answer or "").strip().upper()
    ans_line = f"Official answer key: ({ans})." if ans else "Answer key unknown."
    return (
        f"Explain this SSC CGL Tier-1 MCQ in 4-8 short lines for a student. "
        f"Be factual; if unsure, say so. Do not invent obscure facts.\n"
        f"Subject: {subject}\nTopic: {q.topic}\n"
        f"Question: {q.stem}\n"
        f"Options:\n" + "\n".join(opts) + f"\n{ans_line}\n"
        f"Write only the explanation (no preamble)."
    )


def generate_solution_text(q) -> tuple[str | None, str | None]:
    prompt = _prompt_for(q)
    if getattr(settings, "GROQ_API_KEY", ""):
        return _call_openai_compatible(
            "https://api.groq.com/openai/v1/chat/completions",
            settings.GROQ_API_KEY,
            "llama-3.3-70b-versatile",
            prompt,
        )
    if getattr(settings, "OPENAI_API_KEY", ""):
        return _call_openai_compatible(
            "https://api.openai.com/v1/chat/completions",
            settings.OPENAI_API_KEY,
            "gpt-4o-mini",
            prompt,
        )
    return None, "No AI API key configured."


def _call_openai_compatible(
    url: str, api_key: str, model: str, prompt: str
) -> tuple[str | None, str | None]:
    body = json.dumps(
        {
            "model": model,
            "temperature": 0.2,
            "messages": [
                {
                    "role": "system",
                    "content": "You explain SSC CGL exam questions clearly and briefly.",
                },
                {"role": "user", "content": prompt},
            ],
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")[:300]
        return None, f"AI HTTP {e.code}: {detail}"
    except Exception as e:  # noqa: BLE001
        return None, str(e)

    try:
        text = payload["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError, AttributeError):
        return None, "Unexpected AI response."
    return text or None, None if text else "Empty AI response."
