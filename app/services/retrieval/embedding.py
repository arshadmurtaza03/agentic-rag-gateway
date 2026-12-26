import time
import vertexai
from google.api_core.exceptions import (
    DeadlineExceeded,
    InternalServerError,
    ResourceExhausted,
    ServiceUnavailable,
)
from vertexai.language_models import TextEmbeddingModel
from app.config import settings

model = None
BATCH_SIZE = 10
RETRYABLE_ERRORS = (
    DeadlineExceeded,
    InternalServerError,
    ResourceExhausted,
    ServiceUnavailable,
)


def _call_with_retry(fn, max_retries: int = 4, base_delay: float = 2.0):
    for attempt in range(max_retries):
        try:
            return fn()
        except RETRYABLE_ERRORS:
            if attempt == max_retries - 1:
                raise
            time.sleep(base_delay * (2 ** attempt))


def get_embedding_model():
    global model
    if model is None:
        vertexai.init(project=settings.PROJECT_ID, location=settings.LOCATION)
        model = TextEmbeddingModel.from_pretrained("text-embedding-004")
    return model


def embed_query(query: str):
    """Embeds a single query string using the stable Vertex AI API."""
    emb_model = get_embedding_model()
    embeddings = _call_with_retry(lambda: emb_model.get_embeddings([query]))
    return embeddings[0].values


def embed_texts(texts: list[str]):
    """Embeds a list of text strings in safe batches with retries."""
    emb_model = get_embedding_model()
    all_embeddings = []

    for i in range(0, len(texts), BATCH_SIZE):
        batch = texts[i:i + BATCH_SIZE]
        embeddings = _call_with_retry(lambda b=batch: emb_model.get_embeddings(b))
        all_embeddings.extend([e.values for e in embeddings])

    return all_embeddings