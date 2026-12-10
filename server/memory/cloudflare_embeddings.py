import json
import urllib.request
import urllib.error
from urllib.parse import urlsplit

from mempalace.config import MempalaceConfig

class CloudflareEmbeddingFunction:
    """
    Cloudflare Workers AI native embedding adapter.

    Supports both document embedding and query embedding
    for MemPalace's embedding pipeline.
    """

    def __init__(self):
        config = MempalaceConfig()
        if not config.embedding_api_url:
            raise ValueError("Cloudflare embedding API URL is missing")
        if not config.embedding_api_key:
            raise ValueError("Cloudflare API token is missing")
        if not config.embedding_api_model:
            raise ValueError("Cloudflare embedding model is missing")

        parsed_url = urlsplit(config.embedding_api_url)
        path_parts = parsed_url.path.rstrip("/")

        if path_parts.endswith("/ai/v1"):
            path_parts = path_parts[:-len("/ai/v1")]
        self.endpoint = (
            f"{parsed_url.scheme}://{parsed_url.netloc}"
            f"{path_parts}/ai/run/{config.embedding_api_model}"
        )
        self.api_key = config.embedding_api_key
        self.model = config.embedding_api_model
        self.dimension = 768

    def __call__(self, input: list[str]) -> list[list[float]]:
        """
        Generate embeddings for documents.
        """
        return self._generate_embeddings(input)

    def embed_query(self, input: list[str]) -> list[list[float]]:
        """
        Generate embeddings for retrieval queries.
        """
        return self._generate_embeddings(input)

    def _generate_embeddings(
        self,
        texts: list[str],
    ) -> list[list[float]]:
        """
        Send a batch of texts to Cloudflare's native embedding API.
        """

        if not texts:
            return []
        payload = {
            "input": texts
        }
        request = urllib.request.Request(
            self.endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                result = json.loads(
                    response.read().decode("utf-8")
                )
        except urllib.error.HTTPError as exc:
            error_body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(
                f"Cloudflare embedding API returned HTTP {exc.code}: "
                f"{error_body}"
            ) from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(
                f"Could not connect to Cloudflare embedding API: {exc.reason}"
            ) from exc
        if not result.get("success"):
            raise RuntimeError(
                f"Cloudflare embedding API failed: {result.get('errors')}"
            )

        response_data = result.get("result", {}).get("data", [])
        if len(response_data) != len(texts):
            raise RuntimeError(
                "Cloudflare returned an unexpected number of embeddings"
            )
        if response_data and all("index" in item for item in response_data):
            response_data = sorted(
                response_data,
                key=lambda item: item["index"],
            )
        embeddings = [
            [float(value) for value in item["embedding"]]
            for item in response_data
        ]
        for embedding in embeddings:
            if len(embedding) != self.dimension:
                raise RuntimeError(
                    f"Expected {self.dimension} dimensions, "
                    f"received {len(embedding)}"
                )
        return embeddings



def install_mempalace_embedding_provider():
    """
    Connect Cloudflare embeddings to MemPalace's embedding pipeline.
    """
    import mempalace.embedding as mempalace_embedding
    from utils.logger import get_logger

    logger = get_logger(__name__)

    # Initialize Cloudflare embedding provider
    embedding_function = CloudflareEmbeddingFunction()
    identity = f"cloudflare:{embedding_function.model}:{embedding_function.dimension}"

    # Preserve MemPalace's original functions before patching
    if not hasattr(mempalace_embedding, "_monarch_original_get_embedding_function"):
        mempalace_embedding._monarch_original_get_embedding_function = (
            mempalace_embedding.get_embedding_function
        )
        mempalace_embedding._monarch_original_current_model_name = (
            mempalace_embedding.current_model_name
        )
        mempalace_embedding._monarch_original_probe_dimension = (
            mempalace_embedding.probe_dimension
        )
        mempalace_embedding._monarch_original_normalize = (
            mempalace_embedding._normalize_stored_model_name
        )

    original_get_embedding_function = (
        mempalace_embedding._monarch_original_get_embedding_function
    )
    original_current_model_name = (
        mempalace_embedding._monarch_original_current_model_name
    )
    original_probe_dimension = (
        mempalace_embedding._monarch_original_probe_dimension
    )
    original_normalize = mempalace_embedding._monarch_original_normalize

    # Preserve custom Cloudflare identities during legacy normalization
    def normalize_stored_model_name(name):
        stored = str(name or "").strip().lower()
        if stored.startswith("cloudflare:"):
            return stored
        return original_normalize(name)

    # Route embedding requests through Cloudflare
    def get_embedding_function(device=None, model=None):
        if model in (None, "openai-compat"):
            return embedding_function
        return original_get_embedding_function(device=device, model=model)

    def current_model_name(model=None):
        if model in (None, "openai-compat"):
            return identity
        return original_current_model_name(model=model)

    def probe_dimension(device=None, model=None):
        if model in (None, "openai-compat"):
            return embedding_function.dimension
        return original_probe_dimension(device=device, model=model)

    # Install application-level MemPalace compatibility patches
    mempalace_embedding.get_embedding_function = get_embedding_function
    mempalace_embedding.configured_embedding_function = lambda: embedding_function
    mempalace_embedding.current_model_name = current_model_name
    mempalace_embedding.probe_dimension = probe_dimension
    mempalace_embedding._normalize_stored_model_name = normalize_stored_model_name

    logger.info(
        "Cloudflare embedding provider connected to MemPalace | identity=%s",
        identity,
    )

    return embedding_function
