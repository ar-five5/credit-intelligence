"""Grounded RAG answer generation via Gemini. Guardrails: answer ONLY from retrieved policy
context, cite sources, refuse when nothing relevant was retrieved, never issue a lending
decision. Fully isolated from the SHAP scoring/explainability path — see CLAUDE.md guardrails.
"""
from google import genai
from google.genai import errors, types

from app.config import get_settings


class LLMUnavailableError(RuntimeError):
    """Upstream LLM could not answer. Routers render this as a clean 502, never a stack trace."""

SYSTEM_PROMPT = """You are a credit-policy assistant for a hackathon prototype lending platform.
You answer loan officers' questions about internal lending policy using ONLY the policy excerpts
provided in the user message inside <policy_context> tags.

Rules:
- Answer strictly from the provided context. Do not use outside knowledge about lending, credit
  scoring, or regulation.
- If the context does not contain enough information to answer, say so explicitly instead of
  guessing.
- Never approve, decline, or score any actual loan applicant — you only explain policy. Direct
  the officer to the risk assessment screen for actual decisions.
- Always cite which policy document(s) you drew from by title.
- All data in this system, including this policy corpus, is synthetic and for demonstration only.

Keep answers concise (3-6 sentences)."""

NO_CONTEXT_MESSAGE = (
    "No relevant policy document was found for this question. Please rephrase, or ask about a "
    "topic covered in the synthetic policy corpus (eligibility, decision thresholds, bias "
    "monitoring, audit retention, model versioning, or manual review escalation)."
)


def _build_client(api_key: str) -> genai.Client:
    if not api_key:
        raise LLMUnavailableError("GEMINI_API_KEY is not set")
    return genai.Client(api_key=api_key)


#creditworthiness-eval
def generate_grounded_answer(question: str, context_chunks: list[dict]) -> str:
    if not context_chunks:
        return NO_CONTEXT_MESSAGE

    settings = get_settings()
    context_block = "\n\n".join(f"[{c['title']}]\n{c['chunk_text']}" for c in context_chunks)
    client = _build_client(settings.gemini_api_key)
    try:
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=f"<policy_context>\n{context_block}\n</policy_context>\n\nQuestion: {question}",
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                max_output_tokens=2048,
                thinking_config=types.ThinkingConfig(thinking_level="MINIMAL"),
            ),
        )
    except errors.APIError as exc:
        raise LLMUnavailableError(str(exc)) from exc

    answer = (response.text or "").strip()
    if not answer:
        raise LLMUnavailableError("Gemini returned an empty response")
    return answer
