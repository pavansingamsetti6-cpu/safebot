import os
import httpx
from typing import Optional
import logging
from ..config import settings
import re
import asyncio

def _sanitize_answer(text: str) -> str:
    try:
        original = text or ""
        # Extract fenced code blocks to preserve them
        parts = []
        code_pattern = re.compile(r"```[\s\S]*?```", re.MULTILINE)
        last = 0
        for m in code_pattern.finditer(original):
            # Non-code segment before code
            pre = original[last:m.start()]
            if pre:
                parts.append(("text", pre))
            # Code segment
            parts.append(("code", m.group(0)))
            last = m.end()
        if last < len(original):
            parts.append(("text", original[last:]))

        def sanitize_text(segment: str) -> str:
            # Remove rating/star-only lines
            lines = []
            for ln in segment.splitlines():
                if re.fullmatch(r"[\s★☆⭐*]+", ln.strip()) and len(ln.strip()) >= 3:
                    continue
                lines.append(ln)
            text2 = "\n".join(lines).strip()
            # Split into sentences and deduplicate while preserving order
            s_parts = re.split(r"(?<=[\.!?])\s+|\n+", text2) if text2 else []

            def ngrams(s: str, n: int = 3):
                tokens = re.findall(r"[A-Za-z0-9']+", s.lower())
                return {tuple(tokens[i:i+n]) for i in range(max(0, len(tokens)-n+1))}

            def near_duplicate(a: str, b: str) -> bool:
                A = ngrams(a, 3)
                B = ngrams(b, 3)
                if not A or not B:
                    return a.strip().lower() == b.strip().lower()
                inter = len(A & B)
                uni = len(A | B)
                return (inter / uni) >= 0.7

            seen = set()
            dedup = []
            for p in s_parts:
                ps = p.strip()
                if not ps:
                    continue
                key = ps.lower()
                if key in seen:
                    continue
                if any(near_duplicate(ps, prev) for prev in dedup[-6:]):
                    continue
                seen.add(key)
                dedup.append(ps)
            out = " ".join(dedup).strip()
            out = re.sub(r"\s+", " ", out).strip()
            if len(out) > 2000:
                out = out[:2000].rstrip()
            return out

        rebuilt = []
        for kind, seg in parts:
            if kind == "code":
                rebuilt.append(seg.strip())
            else:
                sanitized = sanitize_text(seg)
                rebuilt.append(sanitized)
        final = "\n".join(s for s in rebuilt if s).strip()
        return final or original.strip()
    except Exception:
        return (text or "").strip()


async def generate_answer(question: str, guidance: Optional[str] = None) -> str:
    provider = settings.LLM_PROVIDER.lower().strip()
    try:
        if provider == "hf":
            # Hugging Face router: support both chat and text completions shapes
            url = settings.HF_API_URL
            headers = {
                "Authorization": f"Bearer {settings.HF_TOKEN}",
                "Content-Type": "application/json",
            }
            mode = (settings.HF_PAYLOAD_MODE or "auto").lower()
            is_chat = (mode == "chat") or (mode == "auto" and "chat/completions" in url)
            # Determine model to use for HF; drop OpenAI-specific model names
            model_name = (settings.LLM_MODEL or "").strip()
            if model_name.lower().startswith("gpt-"):
                model_name = ""
            if is_chat:
                payload = {
                    "model": model_name or None,
                    "messages": [
                        {"role": "system", "content": "You are a helpful assistant. Avoid repetition and do not include rating stars."},
                        *( [{"role": "system", "content": f"Incorporate this prior feedback if helpful: {guidance}"}] if guidance else [] ),
                        {"role": "user", "content": question},
                    ],
                    "temperature": 0.2,
                    "max_tokens": 512,
                    "stream": False,
                }
            else:
                payload = {
                    "model": model_name or None,
                    "prompt": f"Instruction: {guidance}\n\nUser question: {question}\nAnswer:" if guidance else question,
                    "max_tokens": 512,
                    "temperature": 0.2,
                }
            payload = {k: v for k, v in payload.items() if v is not None}
            data = None
            # Simple retry/backoff
            for attempt in range(3):
                try:
                    async with httpx.AsyncClient(timeout=60) as client:
                        r = await client.post(url, headers=headers, json=payload)
                        status_code = r.status_code
                        txt = await r.aread()
                        try:
                            data = httpx.Response(status_code=status_code, content=txt).json()
                        except Exception:
                            data = {"_raw": txt.decode(errors="ignore")}
                        if 200 <= status_code < 300:
                            break
                        logging.warning("HF non-2xx status=%s body=%s", status_code, data)
                except Exception as e:
                    logging.warning("HF request failed (attempt %s): %s", attempt+1, e)
                await asyncio.sleep(0.4 * (attempt + 1))
            # Some routers wrap the payload in a top-level 'data' envelope
            if isinstance(data, dict) and isinstance(data.get("data"), dict) and (
                "choices" in data["data"] or "message" in data["data"] or "outputs" in data["data"]
            ):
                data = data["data"]
            # Parse common shapes
            if isinstance(data, dict):
                # Fast path: expected OpenAI-like chat response
                try:
                    d = data.get("data", data)
                    if isinstance(d, dict) and isinstance(d.get("choices"), list) and d["choices"]:
                        m = d["choices"][0].get("message") if isinstance(d["choices"][0], dict) else None
                        if isinstance(m, dict):
                            c = m.get("content")
                            if isinstance(c, str) and c.strip():
                                return _sanitize_answer(c.strip())
                except Exception:
                    pass
                # OpenAI-like chat
                if "choices" in data and data["choices"]:
                    choice = data["choices"][0]
                    if isinstance(choice, dict):
                        # message.content
                        if "message" in choice and isinstance(choice["message"], dict):
                            content = choice["message"].get("content")
                            if isinstance(content, str):
                                return _sanitize_answer(content.strip())
                            # Some routers return content as list of segments
                            if isinstance(content, list) and content:
                                parts = []
                                for seg in content:
                                    if isinstance(seg, dict):
                                        txt = seg.get("text") or seg.get("content")
                                        if isinstance(txt, str):
                                            parts.append(txt)
                                if parts:
                                    return _sanitize_answer("".join(parts).strip())
                        # delta.content (non-stream final sometimes present)
                        if "delta" in choice and isinstance(choice["delta"], dict):
                            content = choice["delta"].get("content")
                            if isinstance(content, str):
                                return content.strip()
                        # plain text completions
                        if "text" in choice and isinstance(choice["text"], str):
                            return _sanitize_answer(choice["text"].strip())
                    # Some gateways serialize the choice as a string; attempt to parse
                    if isinstance(choice, str):
                        try:
                            import json
                            ch = json.loads(choice)
                            if isinstance(ch, dict):
                                msg = ch.get("message")
                                if isinstance(msg, dict):
                                    cnt = msg.get("content")
                                    if isinstance(cnt, str):
                                        return _sanitize_answer(cnt.strip())
                                txt = ch.get("text")
                                if isinstance(txt, str):
                                    return _sanitize_answer(txt.strip())
                        except Exception:
                            pass
                # Some routers return top-level message
                if "message" in data and isinstance(data["message"], dict):
                    content = data["message"].get("content")
                    if isinstance(content, str):
                        return _sanitize_answer(content.strip())
                # OpenRouter-like output content array
                if "output" in data and isinstance(data["output"], list) and data["output"]:
                    first = data["output"][0]
                    if isinstance(first, dict) and "content" in first and isinstance(first["content"], list) and first["content"]:
                        seg = first["content"][0]
                        if isinstance(seg, dict) and isinstance(seg.get("text"), str):
                            return _sanitize_answer(seg["text"].strip())
                # Generic outputs array
                if "outputs" in data and isinstance(data["outputs"], list) and data["outputs"]:
                    first = data["outputs"][0]
                    if isinstance(first, dict):
                        if isinstance(first.get("text"), str):
                            return _sanitize_answer(first["text"].strip())
                        if isinstance(first.get("content"), str):
                            return _sanitize_answer(first["content"].strip())
            if isinstance(data, dict):
                if "generated_text" in data:
                    return _sanitize_answer(str(data["generated_text"]).strip())
                if "output_text" in data:
                    return _sanitize_answer(str(data["output_text"]).strip())
                # Surface error message if present
                if "error" in data and isinstance(data["error"], dict):
                    msg = data["error"].get("message") or data["error"].get("error")
                    if isinstance(msg, str) and msg:
                        return msg

            # Retry once without model in chat mode if model might be unsupported
            if is_chat and (settings.LLM_MODEL or model_name):
                try:
                    retry_payload = dict(payload)
                    retry_payload.pop("model", None)
                    async with httpx.AsyncClient(timeout=60) as client:
                        r2 = await client.post(url, headers=headers, json=retry_payload)
                        status2 = r2.status_code
                        try:
                            data2 = r2.json()
                        except Exception:
                            data2 = {"_raw": (await r2.aread()).decode(errors="ignore")}
                    if isinstance(data2, dict) and "choices" in data2 and data2["choices"]:
                        ch = data2["choices"][0]
                        if isinstance(ch, dict) and "message" in ch and isinstance(ch["message"], dict):
                            content = ch["message"].get("content")
                            if isinstance(content, str):
                                return _sanitize_answer(content.strip())
                        if isinstance(ch, dict) and "text" in ch and isinstance(ch["text"], str):
                            return _sanitize_answer(ch["text"].strip())
                    if isinstance(data2, dict):
                        if "generated_text" in data2:
                            return _sanitize_answer(str(data2["generated_text"]).strip())
                        if "output_text" in data2:
                            return _sanitize_answer(str(data2["output_text"]).strip())
                        if "error" in data2 and isinstance(data2["error"], dict):
                            msg2 = data2["error"].get("message") or data2["error"].get("error")
                            if isinstance(msg2, str) and msg2:
                                return msg2
                    logging.warning("HF retry (no model) status=%s body=%s", status2, data2)
                except Exception as _e:
                    logging.warning("HF retry failed: %s", _e)
            # If we reached here, parsing failed; return generic fallback
            return "I'm sorry, I couldn't generate an answer right now."
        else:
            # OpenAI Chat Completions style
            url = f"{settings.LLM_API_BASE}/chat/completions"
            headers = {
                "Authorization": f"Bearer {settings.LLM_API_KEY}",
                "Content-Type": "application/json",
            }
            payload = {
                "model": settings.LLM_MODEL,
                "messages": [
                    {"role": "system", "content": "You are a helpful, concise assistant."},
                    *( [{"role": "system", "content": f"Incorporate this prior feedback if helpful: {guidance}"}] if guidance else [] ),
                    {"role": "user", "content": question},
                ],
                "temperature": 0.2,
                "max_tokens": 512,
            }
            async with httpx.AsyncClient(timeout=30) as client:
                r = await client.post(url, headers=headers, json=payload)
                r.raise_for_status()
                data = r.json()
            return data["choices"][0]["message"]["content"].strip()
    except Exception:
        return "I'm sorry, I couldn't generate an answer right now."
