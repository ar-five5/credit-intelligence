"""Grounded RAG answer generation via Claude. Guardrails: answer ONLY from retrieved policy
context, cite sources, refuse when nothing relevant was retrieved, never issue a lending
decision. Fully isolated from the SHAP scoring/explainability path — see CLAUDE.md guardrails.
"""
from anthropic import Anthropic

from app.config import get_settings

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


#creditworthiness-eval
def generate_grounded_answer(question: str, context_chunks: list[dict]) -> str:
    if not context_chunks:
        return NO_CONTEXT_MESSAGE

    settings = get_settings()
    context_block = "\n\n".join(f"[{c['title']}]\n{c['chunk_text']}" for c in context_chunks)
    client = Anthropic(api_key=settings.anthropic_api_key)
    response = client.messages.create(
        model=settings.anthropic_model,
        max_tokens=400,
        system=SYSTEM_PROMPT,
        messages=[{
            "role": "user",
            "content": f"<policy_context>\n{context_block}\n</policy_context>\n\nQuestion: {question}",
        }],
    )
    return response.content[0].text
