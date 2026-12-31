from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import chromadb
import os
import logging

from app.services.llm_service import generate_gita_response

logger = logging.getLogger(__name__)


# Define the user's request
class ChatRequest(BaseModel):
    query: str


router = APIRouter()

# Initialize the local vector database connection
DB_PATH = "./app/db/gita_db"

client = chromadb.PersistentClient(path=DB_PATH)
collection = client.get_collection(name="gita_knowledge")


@router.post("/chat")
def chat_with_gita(request: ChatRequest):
    try:
        # SEARCH: Retrieve top 2 verses
        results = collection.query(
            query_texts=[request.query],
            n_results=2
        )

        # Label the context
        context_blocks = []

        for i in range(len(results["documents"][0])):
            doc = results["documents"][0][i]
            meta = results["metadatas"][0][i]

            # Explicitly label the source
            block = (
                f"--- SOURCE: Bhagavad Gita Verse {meta['chapter']}.{meta['verse']} ---\n"
                f"TEXT & COMMENTARY: {doc}\n"
                f"--- END OF SOURCE ---"
            )

            context_blocks.append(block)

        combined_context = "\n\n".join(context_blocks)

        # GENERATE
        try:
            answer = generate_gita_response(
                request.query,
                combined_context
            )

        except Exception:
            logger.exception("Chat generation failed")
            answer = None

        # Fallback response
        if not answer:
            excerpts = []

            for doc, meta in zip(
                results["documents"][0],
                results["metadatas"][0]
            ):
                meaning = (
                    doc.partition("English Meaning:")[2]
                    .partition("Deep Explanation:")[0]
                    .strip()
                )

                if meaning:
                    excerpts.append(
                        f"BG {meta['chapter']}.{meta['verse']} - {meaning}"
                    )

            answer = (
                "AI guidance is temporarily unavailable. "
                "Here are the closest scripture matches."
            )

            if excerpts:
                answer += "\n\n" + "\n\n".join(excerpts)

        # Return the final response
        return {
            "question": request.query,
            "answer": answer,
            "references": [
                f"BG {m['chapter']}.{m['verse']}"
                for m in results["metadatas"][0]
            ]
        }

    except Exception:
        logger.exception("Chat endpoint failed")

        raise HTTPException(
            status_code=500,
            detail="The connection was interrupted."
        )
