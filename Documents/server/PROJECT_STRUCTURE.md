# PROJECT_STRUCTURE.md — Monarch AI Bot (Server)

---

## A. Project Overview

| Field | Details |
|---|---|
| **Project Name** | Monarch AI Bot (Server) |
| **Project Purpose** | A containerized backend REST API chatbot service. Features dual-layer authentication (HTTP Basic Auth issuing single-active JWT tokens alongside guest user 24-hour expiration), persistent conversations and messages in PostgreSQL (Neon), configured model filtering, Groq LLM completions, per-user long-term conversational memory through MemPalace with Cloudflare Workers AI embeddings, and an optional Hacker News story/comment integration through LangChain tools. |
| **Main Technologies** | Python 3.14, FastAPI, Uvicorn, Groq SDK, LangChain Core, LangChain Groq, LangGraph, PostgreSQL (Neon), psycopg 3, PyJWT, Pydantic, python-dotenv, uv, Docker |
| **High-Level Architecture** | Dockerized FastAPI REST API (`server/main.py`) exposing health, token issuance, model catalog, guest user auth, chat completion, and thread management endpoints. Protected routes enforce Bearer JWT validation against the singleton `api_active_token` record (`id = 1`) in PostgreSQL. Business logic is modularized across `APIAuth/`, `auth/`, `chat/`, `chat_Management/`, `LLM/`, `memory/`, and `data/`; chat requests may selectively enable Hacker News tools in the Groq/LangChain tool-calling path. |

---

## B. Complete Directory Structure

```text
server/
├── APIAuth/
│   ├── basic_auth.py
│   │   └── verify_basic_auth() — Validates HTTP Basic Auth credentials against API_AUTH_USERNAME and API_AUTH_PASSWORD using hmac.compare_digest.
│   ├── generate_jwt.py
│   │   └── generate_jwt() — Generates a signed HS256 JWT access token with unique jti (UUID v4) and iat claims (no expiration claim).
│   ├── token_database.py
│   │   ├── store_active_token() — Upserts the single active JWT jti at id = 1 in api_active_token.
│   │   └── verify_active_token() — Verifies whether a supplied jti matches the active record (id = 1) in api_active_token.
│   └── verify_jwt.py
│       └── verify_jwt() — Decodes and verifies JWT signature, HS256 algorithm, required jti/iat claims, and active database status.
│
├── auth/
│   ├── database.py
│   │   └── get_db_connection() — Opens and returns a psycopg PostgreSQL connection using DATABASE_URL.
│   ├── login.py
│   │   └── login() — Authenticates a guest user by username and user_uuid, enforcing the 24-hour validity window from created_at.
│   └── signup.py
│       └── signup() — Validates username (1–50 chars, trimmed), generates a UUID v4, and inserts a new guest user into users.
│
├── chat/
│   ├── chat_service.py
│   │   └── chat_service() — Orchestrates chat execution: validates inputs, checks 24-hour user eligibility, verifies or creates conversation, fetches history, invokes groq_chat(), persists exchange, and returns response.
│   ├── create_chat.py
│   │   └── create_chat() — Inserts a new conversation row into conversations and returns its metadata.
│   ├── get_history.py
│   │   └── get_chat_history() — Queries messages for a given user_uuid and chat_id ordered chronologically (created_at ASC).
│   └── save_message.py
│       └── save_message() — Inserts a question-answer pair into messages and updates conversations.updated_at to NOW().
│
├── chat_Management/
│   ├── chat_history.py
│   │   └── chat_history() — Validates user_uuid and chat_id UUID formats and delegates to get_chat_history().
│   └── get_all_chats.py
│       └── get_all_chats() — Validates user_uuid and queries all user threads from conversations ordered by updated_at DESC.
│
├── data/
│   ├── integration.py
│   │   ├── hacker_news_search() — LangChain tool for keyword/date-range Hacker News story search.
│   │   ├── hacker_news_fetch_comments() — LangChain tool for retrieving a comment page by story ID.
│   │   ├── hacker_news_get_more_comments() — LangChain tool for retrieving a later comment page.
│   │   ├── HACKER_NEWS_TOOLS — Registry of the three supported Hacker News tools.
│   │   └── get_integration_tools() — Returns a copy of the registered integration tool list.
│   └── hackerNews/
│       └── HackerNews.py
│           ├── connect_hacker_news() — Reads the configured API URL and requests a raw Hacker News response.
│           ├── search_hacker_news() — Calls the Algolia Hacker News search API for stories and an initial comment batch.
│           ├── fetch_hacker_news_comments() — Retrieves story comments from the Hacker News Firebase API using limit/offset pagination.
│           ├── get_more_hacker_news_comments() — Retrieves another comment page.
│           └── clean_output() — Converts HTML-bearing result strings to cleaned text.
│
├── LLM/
│   ├── groq_chat.py
│   │   └── groq_chat() — Validates selected integrations, builds prompt/history/memory context, uses Groq chat.completions.create() when none are selected, or binds selected LangChain tools to Groq and executes requested calls through LangGraph ToolNode.
│   ├── groq_connection.py
│   │   ├── format_created_date() — Formats a Unix timestamp into a UTC date string ("%d %B %Y").
│   │   └── get_available_models() — Fetches active models from Groq API and filters them against the comma-separated GROQ_CHAT_MODELS environment variable.
│   └── prompt.py
│       └── SYSTEM_PROMPT — System prompt string defining Monarch AI's persona, accuracy rules, and token-efficiency instructions.
│
├── memory/
│   ├── cloudflare_embeddings.py
│   │   ├── CloudflareEmbeddingFunction — Calls Cloudflare Workers AI to generate 768-dimensional document and query embeddings.
│   │   └── install_mempalace_embedding_provider() — Installs an application-level adapter so MemPalace embedding calls use the Cloudflare provider.
│   ├── collection.py
│   │   └── get_memory_collection() — Loads MemPalace configuration, installs the embedding provider, and initializes one cached collection.
│   ├── retrieve.py
│   │   └── retrieve_memories() — Queries the user's conversations wing, returning up to the requested results and filtering by similarity threshold.
│   └── store.py
│       └── store_chat_exchange() — Stores a completed user/assistant exchange in the user's conversations wing with user and chat metadata.
│
├── .dockerignore — Excludes .env, caches, virtual environments, and build artifacts from Docker image builds.
├── .env — Local environment configuration (ignored by git and Docker).
├── .gitignore — Git exclusions for .venv/, .env, caches, and /Documents/PROMPT.md.
├── .python-version — Pins Python runtime version to 3.14.
├── Dockerfile — Builds python:3.14-slim image with uv, installs locked dependencies, and runs uvicorn on port 8000.
├── main.py
│   ├── health_check() — GET /health handler; returns operational status JSON.
│   ├── require_basic_auth() — FastAPI dependency; validates HTTP Basic Auth credentials via verify_basic_auth().
│   ├── require_jwt() — FastAPI dependency; validates Bearer JWT via verify_jwt() and yields decoded payload.
│   ├── create_access_token() — POST /token handler; issues a new HS256 JWT and persists its jti in api_active_token.
│   ├── available_models() — GET /models handler; returns configured active Groq models via get_available_models() (requires JWT).
│   ├── user_signup() — POST /signup handler; registers a new guest user via signup() (requires JWT).
│   ├── user_login() — POST /login handler; authenticates a guest user via login() (requires JWT).
│   ├── user_chat() — POST /chat handler; executes chat_service() and returns assistant reply and usage (requires JWT).
│   ├── user_chat_history() — POST /chat/history handler; retrieves conversation messages via chat_history() (requires JWT).
│   └── user_all_chats() — POST /chats handler; lists user conversations via get_all_chats() (requires JWT).
├── pyproject.toml — Project metadata and dependency declarations for monarch-ai-bot.
├── test_groq_models.py
│   ├── format_created_date() — Formats a Unix timestamp into a UTC date string ("%d %B %Y").
│   └── test_groq_models() — Standalone CLI diagnostic script that tests active Groq models with a minimal completion to identify working model IDs for GROQ_CHAT_MODELS.
└── uv.lock — Pinned Python dependency lockfile managed by uv.
```

---

## C. Dependency Overview

### Backend Dependencies (from `server/pyproject.toml`)

| Package | Version Constraint | Purpose |
|---|---|---|
| `dotenv` | `>=0.9.9` | Loads environment variables from `.env` via `load_dotenv()` |
| `fastapi` | `>=0.162.0` | REST API framework, Pydantic request models (`BaseModel`), CORS middleware, and HTTP security dependencies |
| `groq` | `>=1.7.0` | Official Groq SDK for model catalog queries (`models.list()`) and chat completions (`chat.completions.create()`) |
| `langchain-core` | `>=1.9.6` | Defines the Hacker News tools and LangChain message types used by the integration path |
| `langchain-groq` | `>=1.2.1` | Provides `ChatGroq` and tool binding for integration-enabled chat requests |
| `langgraph` | `>=1.3.6` | Executes Groq-requested integration tool calls using `ToolNode` and a `StateGraph` |
| `psycopg[binary]` | `>=3.3.8` | PostgreSQL database driver (`psycopg` 3) executing raw parameterized SQL queries |
| `pyjwt` | `>=2.15.1` | HS256 JWT encoding, signature verification, and claim validation (`jwt`) |
| `uvicorn` | `>=0.54.0` | ASGI server running `main:app` on host `0.0.0.0`, port `8000` |
| `mempalace[pgvector]` | `>=3.12.0` | Long-term conversation memory collection backed by pgvector. |

### Runtime & Packaging

| Tool / Service | Details |
|---|---|
| **Python** | `>=3.14` (pinned in `.python-version` and `python:3.14-slim` base image in `Dockerfile`) |
| **uv** | Package manager (`ghcr.io/astral-sh/uv:latest`) used in `Dockerfile` (`uv sync --frozen --no-install-project`) |
| **PostgreSQL (Neon)** | Application relational data via `DATABASE_URL`; MemPalace pgvector storage uses its configured PostgreSQL connection and namespace. |
| **Groq API** | External LLM inference and model listing API authenticated via `GROQ_API_KEY` |
| **Cloudflare Workers AI** | Embedding API used by the custom MemPalace embedding adapter. |

---

## D. Database Structure

No ORM or migration scripts exist in `server/`. Database tables and constraints are inferred from the parameterized SQL queries across the backend modules:

### Table: `api_active_token`

Tracks the single active API client JWT identifier.

| Column | Inferred Type | Usage / Constraints in SQL | Description |
|---|---|---|---|
| `id` | `INTEGER` | Primary Key (`id = 1` enforced on upsert and lookup) | Singleton row identifier ensuring only one active token exists at a time. |
| `jti` | `UUID` | Not Null | Unique JWT identifier (`jti`) of the currently active Bearer token. |
| `created_at` | `TIMESTAMP` | Updated to `NOW()` on conflict | Timestamp when the active token was stored or replaced. |

### Table: `users`

Stores guest user accounts and enforces the 24-hour validity window.

| Column | Inferred Type | Usage / Constraints in SQL | Description |
|---|---|---|---|
| `user_uuid` | `UUID` | Primary Key (`uuid.uuid4()`) | Server-generated UUID v4 identifier for the guest user. |
| `username` | `VARCHAR(50)` | Unique (`users_username_key`), Not Null | Case-sensitive trimmed username (max 50 characters validated in `signup.py`). |
| `created_at` | `TIMESTAMP` | Not Null, Default `NOW()` | Creation timestamp checked via `created_at > NOW() - INTERVAL '24 hours'`. |

### Table: `conversations`

Stores conversation threads per user.

| Column | Inferred Type | Usage / Constraints in SQL | Description |
|---|---|---|---|
| `chat_id` | `UUID` | Primary Key (DB-generated on insert) | Unique conversation identifier returned via `RETURNING chat_id`. |
| `user_uuid` | `UUID` | Foreign Key referencing `users.user_uuid` | Owner of the conversation thread. |
| `title` | `TEXT` | Nullable | Optional conversation title (selected in `create_chat.py` and `get_all_chats.py`; not populated on insert). |
| `created_at` | `TIMESTAMP` | Not Null | Conversation creation timestamp. |
| `updated_at` | `TIMESTAMP` | Not Null, updated to `NOW()` on message save | Timestamp of latest message activity, used to sort threads descending. |

### Table: `messages`

Stores question-answer pairs within conversations.

| Column | Inferred Type | Usage / Constraints in SQL | Description |
|---|---|---|---|
| `message_id` | `UUID` | Primary Key (DB-generated on insert) | Unique identifier returned on insert in `save_message.py`. |
| `user_uuid` | `UUID` | Foreign Key referencing `users.user_uuid` | Owner of the message exchange. |
| `chat_id` | `UUID` | Foreign Key referencing `conversations.chat_id` | Parent conversation thread. |
| `question` | `TEXT` | Not Null | User prompt submitted to the LLM. |
| `answer` | `TEXT` | Not Null | Assistant response returned by Groq. |
| `model` | `TEXT` | Not Null | Groq model ID (`response.model`) that generated the answer. |
| `created_at` | `TIMESTAMP` | Not Null | Timestamp used for chronological ordering (`ORDER BY created_at ASC`). |

### Relational Relationships & SQL Source Mapping

```text
api_active_token (standalone singleton row, id = 1)

users.user_uuid ──< conversations.user_uuid
users.user_uuid ──< messages.user_uuid
conversations.chat_id ──< messages.chat_id
```

- `APIAuth/token_database.py` — upserts and queries `api_active_token`
- `auth/database.py` — opens `psycopg.connect(DATABASE_URL)`
- `auth/signup.py` — inserts into `users`
- `auth/login.py` — queries `users` with 24-hour validity check
- `chat/chat_service.py` — validates `users` (24-hour check) and `conversations` ownership
- `chat/create_chat.py` — inserts into `conversations`
- `chat/get_history.py` — selects chronological rows from `messages`
- `chat/save_message.py` — inserts into `messages` and updates `conversations.updated_at`
- `chat_Management/get_all_chats.py` — queries user threads from `conversations`
- MemPalace maintains its own pgvector-backed storage; its internal schema is managed by the dependency rather than application SQL or migrations in this repository.

---

## E. API Inventory

All request models are defined in `server/main.py` using Pydantic `BaseModel`, and CORS middleware is configured with `allow_origins=["*"]`, `allow_credentials=False`, `allow_methods=["*"]`, `allow_headers=["*"]`.

| Method | Endpoint | Handler (`main.py`) | Request Schema | Auth Requirement | Error HTTP Statuses | Purpose |
|---|---|---|---|---|---|---|
| `GET` | `/health` | `health_check()` | None | None (Public) | — | Returns server health status. |
| `POST` | `/token` | `create_access_token()` | None | HTTP Basic Auth (`require_basic_auth`) | `401`, `500` | Issues a signed HS256 JWT and stores its `jti` as the single active token. |
| `GET` | `/models` | `available_models()` | None | Bearer JWT (`require_jwt`) | `401`, `500` | Returns active Groq models matching `GROQ_CHAT_MODELS`. |
| `POST` | `/signup` | `user_signup()` | `SignupRequest { username: str }` | Bearer JWT (`require_jwt`) | `401`, `400`, `422` | Registers a new guest user and returns `user_uuid`, `username`, `created_at`. |
| `POST` | `/login` | `user_login()` | `LoginRequest { username: str, user_uuid: str }` | Bearer JWT (`require_jwt`) | `401`, `422` | Authenticates a guest user if within 24 hours of signup. |
| `POST` | `/chat` | `user_chat()` | `ChatRequest { user_uuid: str, model: str, message: str, chat_id: str \| None = None, integrations: list[str] = [] }` | Bearer JWT (`require_jwt`) | `401`, `400`, `422` | Validates user/chat, fetches history and memories, optionally enables supported integration tools, calls Groq, saves exchange, and returns reply + token usage. |
| `POST` | `/chat/history` | `user_chat_history()` | `ChatHistoryRequest { user_uuid: str, chat_id: str }` | Bearer JWT (`require_jwt`) | `401`, `400`, `422` | Returns chronological message history for a user's conversation. |
| `POST` | `/chats` | `user_all_chats()` | `AllChatsRequest { user_uuid: str }` | Bearer JWT (`require_jwt`) | `401`, `400`, `422` | Lists all conversations for a user ordered by `updated_at DESC`. |

---

## F. Environment Configuration

| Variable | Required | Used By | Purpose |
|---|---|---|---|
| `DATABASE_URL` | **Yes** | `auth/database.py` | PostgreSQL connection string passed to `psycopg.connect()`. |
| `GROQ_API_KEY` | **Yes** | `LLM/groq_connection.py`, `LLM/groq_chat.py`, `test_groq_models.py` | API key for authenticating `Groq` SDK calls. |
| `GROQ_CHAT_MODELS` | **Yes** | `LLM/groq_connection.py` | Comma-separated list of Groq model IDs exposed by `GET /models`. |
| `HACKER_NEWS_SEARCH_API_URL` | Required when using Hacker News search | `data/hackerNews/HackerNews.py` | Search integration checks that this setting exists before issuing a Hacker News Algolia search request. |
| `HACKER_NEWS_API_URL` | Used by standalone connector helper | `data/hackerNews/HackerNews.py` | URL used by `connect_hacker_news()` to request a raw Hacker News API response; the registered search/comment tools use their described API URLs directly. |
| `API_AUTH_USERNAME` | **Yes** | `APIAuth/basic_auth.py` | Expected username for HTTP Basic Auth on `POST /token`. |
| `API_AUTH_PASSWORD` | **Yes** | `APIAuth/basic_auth.py` | Expected password for HTTP Basic Auth on `POST /token`. |
| `JWT_SECRET` | **Yes** | `APIAuth/generate_jwt.py`, `APIAuth/verify_jwt.py` | Secret key (minimum 32 UTF-8 bytes) used to sign and verify HS256 JWTs. |
| `JWT_ALGORITHM` | Optional | `APIAuth/generate_jwt.py`, `APIAuth/verify_jwt.py` | JWT signing algorithm (defaults to `"HS256"`; only `"HS256"` is permitted). |
| MemPalace configuration | Required values depend on MemPalace configuration | `memory/collection.py`, `memory/cloudflare_embeddings.py` | Configure the pgvector backend and palace path, plus Cloudflare embedding API URL, token, and model using the names expected by `MempalaceConfig`. The Dockerfile sets `MEMPALACE_BACKEND=pgvector`, `MEMPALACE_EMBEDDING_MODEL=openai-compat`, and `MEMPALACE_PALACE_PATH=/app/mempalace_data`. |
