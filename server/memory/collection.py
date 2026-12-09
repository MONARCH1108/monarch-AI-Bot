from functools import lru_cache
from mempalace.config import MempalaceConfig
from mempalace.palace import get_collection
from dotenv import load_dotenv

load_dotenv()

@lru_cache(maxsize=1)
def get_memory_collection():
    """
    Initialize and return the shared MemPalace collection.
    Uses the configured PostgreSQL pgvector backend.
    """
    config = MempalaceConfig()
    collection = get_collection(
        palace_path=config.palace_path,
        backend=config.backend,
    )
    return collection
