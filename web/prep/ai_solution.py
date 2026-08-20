"""Optional LLM explanations for questions missing a PDF solution."""
from __future__ import annotations

import json
import re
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
        "You are an SSC CGL tutor. Explain in SIMPLE English, like teaching a beginner. "
        "No Hindi. No Hinglish. Short sentences. No fancy words unless you explain them.\n"
        f"Subject: {subject}\nTopic: {q.topic}\n"
        f"Question: {q.stem}\n"
        f"Options:\n" + "\n".join(opts) + f"\n{ans_line}\n\n"
        "Return ONLY JSON with these keys:\n"
        '{"trick":"1-3 lines: the fastest exam trick or formula",'
        '"solution":"step-by-step detailed solution in simple English. '
        'Say why the correct option is right."}\n'
        "Do not add markdown fences or extra text."
    )


def generate_solution_parts(q) -> tuple[dict | None, str | None]:
    prompt = _prompt_for(q)
    raw, err = None, None
    if getattr(settings, "GROQ_API_KEY", ""):
        raw, err = _call_openai_compatible(
            "https://api.groq.com/openai/v1/chat/completions",
            settings.GROQ_API_KEY,
            "llama-3.3-70b-versatile",
            prompt,
        )
    elif getattr(settings, "OPENAI_API_KEY", ""):
        raw, err = _call_openai_compatible(
            "https://api.openai.com/v1/chat/completions",
            settings.OPENAI_API_KEY,
            "gpt-4o-mini",
            prompt,
        )
    else:
        return None, "No AI API key configured."
    if err or not raw:
        return None, err or "Empty AI response."
    parts = _parse_parts(raw)
    if not parts.get("solution") and not parts.get("trick"):
        return {"trick": "", "solution": raw.strip()}, None
    return parts, None


def generate_solution_text(q) -> tuple[str | None, str | None]:
    parts, err = generate_solution_parts(q)
    if err or not parts:
        return None, err
    trick = (parts.get("trick") or "").strip()
    solution = (parts.get("solution") or "").strip()
    chunks = []
    if trick:
        chunks.append("Short trick:\n" + trick)
    if solution:
        chunks.append("Detailed solution:\n" + solution)
    text = "\n\n".join(chunks).strip()
    return text or None, None if text else "Empty AI response."


def _parse_parts(raw: str) -> dict:
    text = (raw or "").strip()
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", text, re.I)
    if fence:
        text = fence.group(1).strip()
    try:
        data = json.loads(text)
        if isinstance(data, dict):
            return {
                "trick": str(data.get("trick") or "").strip(),
                "solution": str(data.get("solution") or data.get("detailed") or "").strip(),
            }
    except json.JSONDecodeError:
        pass
    trick, solution = "", text
    m = re.search(
        r"(?:short\s*)?trick\s*[:\-]\s*([\s\S]*?)(?:detailed\s*solution|solution)\s*[:\-]\s*([\s\S]*)",
        text,
        re.I,
    )
    if m:
        trick, solution = m.group(1).strip(), m.group(2).strip()
    return {"trick": trick, "solution": solution}


def _call_openai_compatible(
    url: str, api_key: str, model: str, prompt: str
) -> tuple[str | None, str | None]:
    body = json.dumps(
        {
            "model": model,
            "temperature": 0.2,
            "max_tokens": 900,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You explain SSC CGL questions in simple English. "
                        "Always return valid JSON with trick and solution."
                    ),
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
