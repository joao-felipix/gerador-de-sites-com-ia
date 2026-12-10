"""Chamadas de IA (Gemini / Claude) + gerador local de fallback.

A chave nunca é salva em disco: ela vem do .env ou da requisição,
só para aquela geração.
"""
import html
import os
import re

import httpx

SYSTEM_PROMPT = """Você é um desenvolvedor web. Gere UMA página HTML completa e válida,
com CSS embutido dentro de <style> e JavaScript dentro de <script> se precisar.
Responda SOMENTE com o código HTML, sem explicação, sem markdown, sem ```.
A página deve ser bonita, responsiva, com hero, seções, botões e rodapé.
Use cores e textos em português do Brasil, de acordo com a descrição do usuário.
"""

FALLBACK_STYLES = {
    "moderno": ("#2563eb", "#0f172a", "#f8fafc"),
    "minimalista": ("#111827", "#ffffff", "#f3f4f6"),
    "escuro": ("#22d3ee", "#0b1220", "#111827"),
    "colorido": ("#f97316", "#1e1b4b", "#fff7ed"),
    "loja": ("#16a34a", "#052e16", "#f0fdf4"),
    "portfolio": ("#7c3aed", "#111827", "#faf5ff"),
    "landing": ("#db2777", "#1f2937", "#fdf2f8"),
}


def _clean_code(text: str) -> str:
    """Tira cercas de markdown (```html ...) se a IA devolver com elas."""
    text = text.strip()
    text = re.sub(r"^```(?:html)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    return text.strip()


async def call_gemini(prompt: str, api_key: str, model: str = "gemini-2.5-flash") -> str:
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}"
        ":generateContent"
    )
    payload = {
        "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"parts": [{"text": prompt}]}],
    }
    async with httpx.AsyncClient(timeout=90) as client:
        resp = await client.post(
            url, params={"key": api_key}, json=payload
        )
        resp.raise_for_status()
        data = resp.json()
    return _clean_code(
        data["candidates"][0]["content"]["parts"][0]["text"]
    )


async def call_claude(prompt: str, api_key: str, model: str = "claude-sonnet-4-5") -> str:
    url = "https://api.anthropic.com/v1/messages"
    headers = {
        "x-api-key": api_key,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    }
    payload = {
        "model": model,
        "max_tokens": 4096,
        "system": SYSTEM_PROMPT,
        "messages": [{"role": "user", "content": prompt}],
    }
    async with httpx.AsyncClient(timeout=90) as client:
        resp = await client.post(url, headers=headers, json=payload)
        resp.raise_for_status()
        data = resp.json()
    return _clean_code(data["content"][0]["text"])


def fallback_html(prompt: str, style: str = "moderno") -> str:
    """Modelo local, sem IA: monta uma página bonita com a descrição do usuário."""
    title = prompt.strip().split(".")[0][:70] or "Meu site"
    title = title[0].upper() + title[1:] if title else "Meu site"
    color, dark, light = FALLBACK_STYLES.get(style, FALLBACK_STYLES["moderno"])
    safe_prompt = html.escape(prompt.strip())
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{html.escape(title)}</title>
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; font-family: Arial, Helvetica, sans-serif; }}
  body {{ background: {light}; color: {dark}; line-height: 1.6; }}
  header {{ background: {dark}; color: #fff; padding: 20px 40px; display: flex; justify-content: space-between; align-items: center; }}
  header a {{ color: #fff; text-decoration: none; margin-left: 20px; }}
  .hero {{ background: {color}; color: #fff; padding: 80px 40px; text-align: center; }}
  .hero h1 {{ font-size: 42px; margin-bottom: 16px; }}
  .hero p {{ font-size: 18px; max-width: 600px; margin: 0 auto 24px; }}
  .btn {{ display: inline-block; background: #fff; color: {dark}; padding: 12px 28px; border-radius: 8px; text-decoration: none; font-weight: bold; }}
  section {{ padding: 60px 40px; max-width: 1000px; margin: 0 auto; }}
  .cards {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 20px; margin-top: 24px; }}
  .card {{ background: #fff; border: 1px solid #e5e7eb; border-radius: 12px; padding: 24px; }}
  .card h3 {{ color: {color}; margin-bottom: 8px; }}
  footer {{ background: {dark}; color: #fff; text-align: center; padding: 24px; }}
</style>
</head>
<body>
<header><strong>{html.escape(title)}</strong><nav><a href="#sobre">Sobre</a><a href="#servicos">Serviços</a><a href="#contato">Contato</a></nav></header>
<section class="hero"><h1>{html.escape(title)}</h1><p>{safe_prompt}</p><a class="btn" href="#contato">Fale conosco</a></section>
<section id="sobre"><h2>Sobre</h2><p>{safe_prompt}</p></section>
<section id="servicos"><h2>O que oferecemos</h2><div class="cards">
<div class="card"><h3>Qualidade</h3><p>Atendimento e produto pensados para você.</p></div>
<div class="card"><h3>Confiança</h3><p>Compromisso com prazos e com o resultado.</p></div>
<div class="card"><h3>Preço justo</h3><p>Um bom serviço, sem complicação.</p></div>
</div></section>
<section id="contato"><h2>Contato</h2><p>Entre em contato pelo WhatsApp ou e-mail e faça seu pedido.</p></section>
<footer><p>Feito com o Gerador de Sites com IA</p></footer>
</body>
</html>"""


async def generate_site(prompt: str, style: str, provider: str, api_key: str | None = None):
    """Retorna (html, provedor_usado). Tenta IA; sem chave, usa o fallback local."""
    full_prompt = (
        f"Crie um site: {prompt}\nEstilo visual: {style}. "
        "Página única, completa, em português."
    )
    gemini_key = api_key if provider in ("gemini", "auto") else None
    claude_key = api_key if provider in ("claude", "auto") else None
    if provider == "auto":
        gemini_key = api_key or os.getenv("GEMINI_API_KEY")
        claude_key = api_key or os.getenv("ANTHROPIC_API_KEY")

    if provider in ("gemini", "auto") and (api_key or os.getenv("GEMINI_API_KEY")):
        try:
            key = api_key or os.getenv("GEMINI_API_KEY")
            return await call_gemini(full_prompt, key, os.getenv("GEMINI_MODEL", "gemini-2.5-flash")), "gemini"
        except Exception as e:
            if provider == "gemini":
                raise RuntimeError(f"Gemini falhou: {e}")
    if provider in ("claude", "auto") and (api_key or os.getenv("ANTHROPIC_API_KEY")):
        try:
            key = api_key or os.getenv("ANTHROPIC_API_KEY")
            return await call_claude(full_prompt, key, os.getenv("CLAUDE_MODEL", "claude-sonnet-4-5")), "claude"
        except Exception as e:
            if provider == "claude":
                raise RuntimeError(f"Claude falhou: {e}")

    if provider in ("gemini", "claude"):
        # Pediu um provedor específico, mas não há chave: avisa no retorno via fallback
        return fallback_html(prompt, style), f"local (sem chave de {provider})"
    return fallback_html(prompt, style), "local"
