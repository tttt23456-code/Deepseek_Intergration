import numpy as np
import chromadb
from functools import lru_cache

# Initialize Chroma Client (Singleton pattern recommended in production)
client = chromadb.PersistentClient(path="./your_db_path")
collection = client.get_collection(name="news_collection")

# MOCK: Replace this with your actual GTE-Qwen API wrapper
def get_gte_embeddings(texts: list[str]) -> list[list[float]]:
    """
    Wrapper for your GTE-Qwen API.
    Returns a list of normalized vectors.
    """
    # ... API Call logic here ...
    # return response.json()['embeddings']
    pass

@lru_cache(maxsize=1)
def _get_cached_tag_embeddings(tags_tuple):
    """
    Memoization to prevent re-embedding tags on every classification.
    We convert list to tuple because lists are not hashable.
    """
    return np.array(get_gte_embeddings(list(tags_tuple)))

def classify_news_item(news_id: str, available_tags: list[str], threshold: float = 0.45) -> str:
    """
    Performs Zero-Shot classification using Cosine Similarity.
    
    Args:
        news_id: The ID of the document in ChromaDB.
        available_tags: List of strings e.g., ['Politics', 'Tech', 'Finance'].
        threshold: Minimum similarity score (0.0 to 1.0) to assign a tag.
    
    Returns:
        The matching tag string OR "Uncategorized".
    """
    
    # 1. Fetch the pre-computed Document Vector from Chroma
    # We only request the embedding, not the document text, to save bandwidth.
    result = collection.get(
        ids=[news_id],
        include=['embeddings']
    )
    
    if not result['embeddings']:
        raise ValueError(f"News ID {news_id} not found in vector store.")
    
    # Shape: (1, Embedding_Dim)
    doc_vector = np.array(result['embeddings'][0])

    # 2. Get Tag Vectors (Cached)
    # Shape: (Num_Tags, Embedding_Dim)
    tag_vectors = _get_cached_tag_embeddings(tuple(available_tags))

    # 3. Compute Cosine Similarity
    # Since GTE models typically output normalized vectors (L2 norm = 1),
    # Cosine Similarity is just the Dot Product.
    # Result Shape: (Num_Tags,)
    scores = np.dot(tag_vectors, doc_vector)

    # 4. Argmax to find the best match
    best_idx = np.argmax(scores)
    best_score = scores[best_idx]

    # 5. Threshold Guardrail
    if best_score >= threshold:
        return available_tags[best_idx]
    
    return "Uncategorized"