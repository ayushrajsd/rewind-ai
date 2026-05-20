from __future__ import annotations
from typing import List, Optional
from openai import OpenAI
from src.config import OPENAI_API_KEY, GENERATION_MODEL
from src.retrieval.vector_store import SearchResult

_client: Optional[OpenAI] = None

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


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(api_key=OPENAI_API_KEY)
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
    response = client.chat.completions.create(
        model=GENERATION_MODEL,
        messages=[
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        max_tokens=1024,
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

    usage = response.usage
    return {
        "answer": response.choices[0].message.content,
        "sources": sources,
        "model": response.model,
        "usage": {
            "input_tokens": usage.prompt_tokens if usage else 0,
            "output_tokens": usage.completion_tokens if usage else 0,
        },
    }
