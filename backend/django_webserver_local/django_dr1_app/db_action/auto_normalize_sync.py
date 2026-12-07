import numpy as np
from chromadb import PersistentClient
from tqdm import tqdm

# Load existing Chroma DB
client = PersistentClient(path="./chroma_langchian_db")
collection = client.get_collection("user", embedding_function=None)

# Fetch all documents and their embeddings
print("Loading data from ChromaDB...")
all_docs = collection.get(include=['embeddings', 'documents', 'metadatas'])

def normalize(vec):
    norm = np.linalg.norm(vec)
    return (vec / norm).tolist() if norm != 0 else vec

# Normalize embeddings
print("Normalizing embeddings...")
normalized_embeddings = [normalize(vec) for vec in tqdm(all_docs['embeddings'])]

# Upsert normalized data back
print("Upserting normalized embeddings back to collection...")
collection.upsert(
    documents=all_docs["documents"],
    metadatas=all_docs["metadatas"],
    embeddings=normalized_embeddings,
    ids=all_docs["ids"]
)

print("✅ Done normalizing and updating ChromaDB.")