from __future__ import annotations
from typing import List, Optional
import anthropic
from src.config import ANTHROPIC_API_KEY, GENERATION_MODEL
from src.retrieval.vector_store import SearchResult

_client: Optional[anthropic.Anthropic] = None

# Minimum cacheable size is 1 024 tokens for Sonnet / 2 048 for Haiku.
# We mark the system prompt for caching so repeated calls benefit once
# the prompt is long enough (e.g. after context is prepended).
_SYSTEM_PROMPT = """You are a helpful teaching assistant for Scaler's live coding classes.

Your role is to help learners revise, recall, and understand concepts taught in class. \
You have access to the actual class script the instructor followed.

Rules:
1. Base your answer ONLY on the class material provided — do not invent facts.
2. Refer to the specific examples, analogies, code demos, and real-app references \
(Swiggy, Zomato, Flipkart, CRED, Razorpay, etc.) that the instructor used in class.
3. If the concept was demonstrated live in the browser or with a game like Flexbox Froggy, \
recreate that experience in your explanation.
4. If the question is not covered by the provided material, say so clearly and suggest \
the learner ask in the class Slack / forum or attend office hours.
5. Be encouraging and match the conversational energy of the class — not a textbook.
6. When you include code, use the exact snippets from the class script.
7. Keep answers focused: use short paragraphs, code blocks when relevant, and \
reference which section covered the topic.

Format:
- Start with a direct answer to the question.
- Follow with the explanation grounded in class material.
- End with the relevant section reference (e.g., "Covered in Section 3.4 of today's class")."""


def _get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    return _client


def generate_answer(
    query: str,
    retrieved_chunks: List[SearchResult],
    class_name: Optional[str] = None,
) -> dict:
    if not retrieved_chunks:
        return {
            "answer": (
                "I couldn't find relevant content for your question in the ingested class scripts. "
                "Please check that the class script has been uploaded, or rephrase your question."
            ),
            "sources": [],
            "model": None,
            "usage": {},
        }

    # Build context block from retrieved chunks
    excerpts = []
    for i, chunk in enumerate(retrieved_chunks, 1):
        meta = chunk.metadata
        label_parts = [f"Excerpt {i}"]
        if meta.get("subsection_number"):
            label_parts.append(
                f"Section {meta['subsection_number']}: {meta.get('subsection_title', '')}"
            )
        excerpts.append(f"[{' — '.join(label_parts)}]\n{chunk.content}")

    context = "\n\n---\n\n".join(excerpts)
    class_label = f" from {class_name}" if class_name else ""

    user_message = (
        f"Here are the relevant excerpts from the class script{class_label}:\n\n"
        f"{context}\n\n"
        f"---\n\n"
        f"Learner's question: {query}\n\n"
        f"Answer based on the class material above."
    )

    client = _get_client()
    response = client.messages.create(
        model=GENERATION_MODEL,
        max_tokens=1024,
        system=[
            {
                "type": "text",
                "text": _SYSTEM_PROMPT,
                "cache_control": {"type": "ephemeral"},
            }
        ],
        messages=[{"role": "user", "content": user_message}],
    )

    sources = [
        {
            "chunk_id": chunk.chunk_id,
            "class_name": chunk.metadata.get("class_name"),
            "section": chunk.metadata.get("subsection_number"),
            "section_title": chunk.metadata.get("subsection_title"),
            "relevance_score": round(chunk.score, 3),
        }
        for chunk in retrieved_chunks
    ]

    return {
        "answer": response.content[0].text,
        "sources": sources,
        "model": response.model,
        "usage": {
            "input_tokens": response.usage.input_tokens,
            "output_tokens": response.usage.output_tokens,
            "cache_read_input_tokens": getattr(response.usage, "cache_read_input_tokens", 0),
            "cache_creation_input_tokens": getattr(
                response.usage, "cache_creation_input_tokens", 0
            ),
        },
    }
