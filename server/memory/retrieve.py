from uuid import UUID
from memory.collection import get_memory_collection

def retrieve_memories(
    *,
    user_uuid: str,
    query: str,
    n_results: int = 5,
    min_similarity: float = 0.50,
) -> dict:
    """
    Retrieve relevant memories belonging to a specific user
    using MemPalace's native collection query.

    Memories below the minimum similarity threshold are excluded.
    """

    normalized_user_uuid = str(UUID(str(user_uuid)))
    search_query = (query or "").strip()

    if not search_query:
        return {
            "query": search_query,
            "results": [],
            "total_before_filter": 0,
            "min_similarity": min_similarity,
        }

    user_wing = f"user_{normalized_user_uuid}"
    collection = get_memory_collection()

    result = collection.query(
        query_texts=[search_query],
        n_results=n_results,
        where={
            "$and": [
                {"wing": user_wing},
                {"room": "conversations"},
            ]
        },
        include=["documents", "metadatas", "distances"],
    )

    ids = result["ids"][0]
    documents = result["documents"][0]
    metadatas = result["metadatas"][0]
    distances = result["distances"][0]

    memories = []

    for drawer_id, document, metadata, distance in zip(
        ids, documents, metadatas, distances
    ):
        similarity = 1 - distance

        if similarity < min_similarity:
            continue

        memories.append({
            "drawer_id": drawer_id,
            "text": document,
            "wing": metadata.get("wing"),
            "room": metadata.get("room"),
            "chat_id": metadata.get("chat_id"),
            "similarity": round(similarity, 3),
            "distance": round(distance, 4),
        })

    return {
        "query": search_query,
        "filters": {
            "wing": user_wing,
            "room": "conversations",
        },
        "total_before_filter": len(ids),
        "total_after_filter": len(memories),
        "min_similarity": min_similarity,
        "results": memories,
        "distance_metric": "cosine",
    }
