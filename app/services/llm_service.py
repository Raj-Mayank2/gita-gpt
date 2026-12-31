import logging

import requests

from app.core.config import settings

logger = logging.getLogger(__name__)


def generate_gita_response(question, retrieved_verses):
    system_content = (
        "You are 'Gita GPT', a digital embodiment of Lord Krishna's wisdom. "
        "Your goal is to provide practical life advice rooted deeply in the Bhagavad Gita.\n\n"
        "RESPONSE STRUCTURE:\n"
        "1. GROUNDING: Start with a compassionate acknowledgement of the user's struggle.\n"
        "2. THE VERSE: Quote the most relevant Verse Number (e.g., 2.47) and its Sanskrit or English meaning.\n"
        "3. THE LESSON: Explain the philosophy behind this verse simply.\n"
        "4. DHARMA ACTION: Give one practical, modern step the user can take right now.\n\n"
        "If you are unsure, do not make up verses. Stay silent on things not in the Gita."
    )

    if not settings.GROQ_API_KEY:
        logger.warning("GROQ_API_KEY is missing")
        return None

    try:
        response = requests.post(
            "	https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.GROQ_API_KEY}"
            },
            json={
                "model": settings.LLM_MODEL,
                "messages": [
                    {
                        "role": "system",
                        "content": system_content
                    },
                    {
                        "role": "user",
                        "content": f"Shastras Context:\n{retrieved_verses}\n\nUser Question: {question}"
                    },
                ],
                "max_completion_tokens": 2048,
                "temperature": 0.3,
            },
            timeout=(5, 45),
        )

        response.raise_for_status()

        answer = response.json()["choices"][0]["message"]["content"]

        return answer.strip() if isinstance(answer, str) and answer.strip() else None

    except (
        requests.RequestException,
        ValueError,
        KeyError,
        IndexError,
        TypeError
    ) as exc:
        logger.warning(
            "Generation failed for %s (%s, HTTP %s)",
            settings.LLM_MODEL,
            type(exc).__name__,
            getattr(getattr(exc, "response", None), "status_code", None)
        )
        return None
