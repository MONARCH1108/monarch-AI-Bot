from functools import lru_cache
from dotenv import load_dotenv
from mempalace.config import MempalaceConfig
from mempalace.palace import get_collection
from memory.cloudflare_embeddings import install_mempalace_embedding_provider
from utils.logger import get_logger

logger = get_logger(__name__)
load_dotenv()

@lru_cache(maxsize=1)
def get_memory_collection():
    """
    Initialize and return the shared MemPalace collection.
    Uses PostgreSQL pgvector with Cloudflare embeddings.
    """
    logger.info("Initializing MemPalace collection")
    try:
        config = MempalaceConfig()
        logger.info("MemPalace configuration loaded | backend=%s", config.backend)
        # Memory diagnostics
        logger.info(
            "MEMORY DIAGNOSTICS | backend=%s | palace_path=%s",
            config.backend,
            config.palace_path,
        )
        logger.info(
            "MEMORY DIAGNOSTICS | shared_namespace=%s",
            getattr(config, "pgvector_shared_namespace", "NOT_FOUND"),
        )
        logger.info(
            "MEMORY DIAGNOSTICS | namespace=%s",
            getattr(config, "pgvector_namespace", "NOT_FOUND"),
        )
        embedding_function = install_mempalace_embedding_provider()
        logger.info(
            "Cloudflare embedding provider installed | model=%s | dimension=%s",
            embedding_function.model,
            embedding_function.dimension,
        )
        collection = get_collection(
            palace_path=config.palace_path,
            backend=config.backend,
        )
        logger.info("MemPalace collection initialized successfully")
        return collection
    except Exception:
        logger.exception("MemPalace collection initialization failed")
        raise
