from functools import lru_cache
from mempalace.config import MempalaceConfig
from mempalace.palace import get_collection
from dotenv import load_dotenv
from utils.logger import get_logger

logger = get_logger(__name__)
load_dotenv()

@lru_cache(maxsize=1)
def get_memory_collection():
    """
    Initialize and return the shared MemPalace collection.
    Uses the configured PostgreSQL pgvector backend.
    """
    logger.info("Initializing MemPalace collection")
    try:
        config = MempalaceConfig()
        logger.info("MemPalace configuration loaded | backend=%s | embedding_model=%s", config.backend, config.embedding_model)
        collection = get_collection(
            palace_path=config.palace_path,
            backend=config.backend,
        )
        logger.info("MemPalace collection initialized successfully")
        return collection
    except Exception:
        logger.exception("MemPalace collection initialization failed")
        raise
