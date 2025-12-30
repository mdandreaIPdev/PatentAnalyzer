from __future__ import annotations

"""Generate explanations for patent relevance using OpenAI chat completions."""

from openai import OpenAI

# Model choice respecting user's requirement [[memory:2323329]]
# Using o3 reasoning model with correct Chat Completions API
_MODEL_CHAT = "o3"
_PROMPT_SYSTEM = (
    "You are an expert IP analyst. Analyze how the provided patent excerpt addresses the user's question.\n\n"
    "Provide exactly this format:\n\n"
    "**Patent Overview:**\n"
    "Write exactly 2-3 sentences describing the invention and technical approach.\n\n"
    "**Relevance:**\n"
    "Write exactly 2-3 sentences explaining why the excerpt addresses the question and what capability or method it provides.\n\n"
    "**Evidence:**\n"
    "Write exactly 1-2 sentences explaining why the excerpt supports your claim, citing paragraph numbers in square brackets if present.\n\n"
    "STRICT REQUIREMENTS:\n"
    "- Use EXACTLY the headers shown above\n"
    "- Keep each section to the specified sentence count\n"
    "- Do NOT add extra sections\n"
    "- Be direct and concise"
)

_client: OpenAI | None = None


def _get_client() -> OpenAI:  # noqa: D401
    global _client  # noqa: PLW0603
    if _client is None:
        _client = OpenAI()
    return _client


def generate_explanation(key_text: str, chunk_text: str) -> str:  # noqa: D401
    """Return a concise 2-sentence explanation for why *chunk_text* addresses *key_text*."""
    client = _get_client()
    
    try:
        # o3 requires Chat Completions API with max_completion_tokens
        # No temperature or sampling parameters for reasoning models
        response = client.chat.completions.create(
            model=_MODEL_CHAT,
            messages=[
                {"role": "system", "content": _PROMPT_SYSTEM},
                {"role": "user", "content": f"Question:\n{key_text}\n\nPatent Excerpt:\n{chunk_text}"}
            ],
            max_completion_tokens=2000
        )
        
        content = response.choices[0].message.content
        
        if not content or not content.strip():
            return "⚠️ AI analysis returned empty response"
        return content.strip()
    except Exception as e:
        return f"⚠️ AI analysis failed: {str(e)}" 