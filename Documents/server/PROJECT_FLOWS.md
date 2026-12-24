# PROJECT_FLOWS.md — Monarch AI Bot (Server)

---

## A. Application Overview

The Monarch AI Bot server is a containerized FastAPI REST API (`server/main.py`) built with Python 3.14, `psycopg 3`, `PyJWT`, and the `groq` SDK. It persists active API tokens, guest accounts, conversation threads, and message histories in PostgreSQL (Neon), delegates LLM completions and model catalog lookups to Groq, and uses MemPalace with Cloudflare Workers AI embeddings for per-user long-term conversation memory.

### High-Level Backend Architecture Diagram

```mermaid
flowchart LR
    Client["API Client / Frontend"]
    Uvicorn["Uvicorn ASGI Server<br/>(Docker Port 8000)"]
    FastAPI["FastAPI App<br/>(main.py)"]
    APIAuth["APIAuth/<br/>(basic_auth, generate_jwt, verify_jwt, token_database)"]
    Auth["auth/<br/>(database, signup, login)"]
    Chat["chat/<br/>(chat_service, create_chat, get_history, save_message)"]
    ChatMgmt["chat_Management/<br/>(chat_history, get_all_chats)"]
    LLM["LLM/<br/>(groq_connection, groq_chat, prompt)"]
    Integration["data/<br/>(Hacker News tools + API adapter)"]
    Memory["memory/<br/>(MemPalace + Cloudflare embeddings)"]
    Postgres[("Neon PostgreSQL")]
    Groq["Groq Cloud API"]
    Cloudflare["Cloudflare Workers AI Embeddings"]

    Client -->|HTTPS / JSON| Uvicorn
    Uvicorn --> FastAPI
    FastAPI -->|Basic Auth & Bearer JWT| APIAuth
    APIAuth -->|Upsert / Verify jti| Postgres
    FastAPI -->|Signup & Login| Auth
    FastAPI -->|Chat Execution| Chat
    FastAPI -->|History & Thread Listing| ChatMgmt
    Auth -->|SQL Queries| Postgres
    Chat -->|SQL Queries| Postgres
    Chat -->|Retrieve and store memories| Memory
    Memory -->|pgvector collection| Postgres
    Memory -->|Embedding requests| Cloudflare
    ChatMgmt -->|SQL Queries| Postgres
    Chat -->|Completions| LLM
    LLM -->|Selected tool calls| Integration
    Integration -->|Algolia story search| HNSearch["Hacker News Algolia API"]
    Integration -->|Story/comment items| HNFirebase["Hacker News Firebase API"]
    FastAPI -->|Model Catalog| LLM
    LLM -->|models.list & completions| Groq
```

---

## B. Application Initialization

1. **Container Startup (`server/Dockerfile`)**:
   - Uses `python:3.14-slim` and installs locked dependencies into `/app/.venv` with `uv sync --frozen --no-install-project`.
   - Exposes port `8000` and launches `uvicorn main:app --host 0.0.0.0 --port 8000`.
2. **Module Loading (`server/main.py`)**:
   - Instantiates `app = FastAPI()`.
   - Registers `CORSMiddleware` with `allow_origins=["*"]`, `allow_credentials=False`, `allow_methods=["*"]`, and `allow_headers=["*"]`.
   - Instantiates `basic_security = HTTPBasic()` and `bearer_security = HTTPBearer()`.
   - Imported service modules call `load_dotenv()` (`APIAuth/basic_auth.py`, `APIAuth/generate_jwt.py`, `APIAuth/verify_jwt.py`, `auth/database.py`, `LLM/groq_chat.py`, `LLM/groq_connection.py`) so environment variables from `server/.env` are available locally.

---

## C. Authentication Flows

The backend implements two independent authentication layers:
1. **API Client Authentication (`APIAuth/`)**: HTTP Basic Auth issues a signed HS256 JWT whose `jti` is recorded in `api_active_token` (`id = 1`).
2. **Guest User Identity (`auth/`)**: Username + server-generated UUID v4 accounts valid for 24 hours from creation.

### Tier 1: API Client Token Issuance and Verification

```mermaid
sequenceDiagram
    participant Client
    participant Main as main.py
    participant Basic as APIAuth/basic_auth.py
    participant GenJWT as APIAuth/generate_jwt.py
    participant TokenDB as APIAuth/token_database.py
    participant VerifyJWT as APIAuth/verify_jwt.py
    participant DB as PostgreSQL

    Note over Client,DB: 1. Token Generation (POST /token)
    Client->>Main: POST /token (Authorization: Basic base64(user:pass))
    Main->>Basic: require_basic_auth -> verify_basic_auth(username, password)
    Basic->>Basic: hmac.compare_digest against API_AUTH_USERNAME & API_AUTH_PASSWORD
    alt Invalid Credentials or Missing Config
        Basic-->>Main: {success: false, error}
        Main-->>Client: 401 Unauthorized (WWW-Authenticate: Basic)
    else Valid Credentials
        Main->>GenJWT: generate_jwt()
        GenJWT->>GenJWT: Validate JWT_SECRET (>=32 bytes) & HS256, encode {jti: uuid4(), iat: utcnow}
        GenJWT-->>Main: {success: true, token, token_type: "Bearer", jti}
        Main->>TokenDB: store_active_token(jti)
        TokenDB->>DB: INSERT INTO api_active_token (id, jti) VALUES (1, %s) ON CONFLICT (id) DO UPDATE SET jti = EXCLUDED.jti, created_at = NOW()
        DB-->>TokenDB: jti, created_at
        TokenDB-->>Main: {success: true}
        Main-->>Client: 200 OK {success, message, token, token_type, jti}
    end

    Note over Client,DB: 2. Protected Request Verification (require_jwt)
    Client->>Main: Protected Request (Authorization: Bearer <token>)
    Main->>VerifyJWT: require_jwt -> verify_jwt(credentials.credentials)
    VerifyJWT->>VerifyJWT: jwt.decode(token, JWT_SECRET, algorithms=["HS256"], options={"require": ["jti", "iat"]})
    alt Decode / Signature Failure
        VerifyJWT-->>Main: {success: false, error}
        Main-->>Client: 401 Unauthorized (WWW-Authenticate: Bearer)
    else Signature Valid
        VerifyJWT->>TokenDB: verify_active_token(payload["jti"])
        TokenDB->>DB: SELECT jti FROM api_active_token WHERE id = 1 AND jti = %s
        DB-->>TokenDB: Row or None
        alt Mismatch / Revoked
            TokenDB-->>VerifyJWT: {success: false, error: "Token revoked or no longer valid."}
            VerifyJWT-->>Main: {success: false, error}
            Main-->>Client: 401 Unauthorized (WWW-Authenticate: Bearer)
        else Active Token Matches
            TokenDB-->>VerifyJWT: {success: true}
            VerifyJWT-->>Main: {success: true, payload}
            Main->>Main: Execute route handler
        end
    end
```

### Tier 2: Guest Signup and Login

```mermaid
sequenceDiagram
    participant Client
    participant Main as main.py
    participant Signup as auth/signup.py
    participant Login as auth/login.py
    participant DB as PostgreSQL

    Note over Client,DB: Guest Signup (POST /signup + Bearer JWT)
    Client->>Main: POST /signup {username}
    Main->>Signup: signup(request.username)
    Signup->>Signup: Trim username, enforce length <= 50, generate uuid.uuid4()
    Signup->>DB: INSERT INTO users (user_uuid, username) VALUES (%s, %s) RETURNING user_uuid, username, created_at
    alt UniqueViolation / Validation Error
        Signup-->>Main: {success: false, error}
        Main-->>Client: 400 Bad Request
    else Success
        DB-->>Signup: user_uuid, username, created_at
        Signup-->>Main: {success: true, message: "Signup successful.", user: {...}}
        Main-->>Client: 200 OK
    end

    Note over Client,DB: Guest Login (POST /login + Bearer JWT)
    Client->>Main: POST /login {username, user_uuid}
    Main->>Login: login(request.username, request.user_uuid)
    Login->>Login: Trim username, parse UUID(user_uuid)
    Login->>DB: SELECT user_uuid, username, created_at, (created_at > NOW() - INTERVAL '24 hours') AS is_valid FROM users WHERE username = %s AND user_uuid = %s
    DB-->>Login: Row or None
    alt User Not Found or Expired (>24h)
        Login-->>Main: {success: false, error}
        Main-->>Client: 401 Unauthorized
    else Active Account
        Login-->>Main: {success: true, message: "Login successful.", user: {...}}
        Main-->>Client: 200 OK
    end
```

---

## D. Endpoint Execution Flows

### 1. Health Check (`GET /health`)
- Public endpoint (no dependencies).
- `health_check()` in `main.py` immediately returns `{"success": true, "status": "healthy", "message": "Monarch AI Bot server is running."}`.

### 2. Model Catalog (`GET /models`)
- Protected by `Depends(require_jwt)`.
- `available_models()` calls `get_available_models()` in `LLM/groq_connection.py`:
  1. Validates `GROQ_API_KEY` and `GROQ_CHAT_MODELS` environment variables.
  2. Splits `GROQ_CHAT_MODELS` on `,` and strips whitespace to build `model_ids`.
  3. Calls `Groq(api_key=api_key).models.list()` and indexes active models (`if getattr(model, "active", True)`).
  4. Iterates through `model_ids` in configured order, keeping only models present in `available_models`, formatting `created` via `format_created_date(model.created)`.
  5. Returns `{"success": true, "total_models": len(filtered_models), "models": filtered_models}`.
- On failure (`not response["success"]`), `main.py` raises `HTTPException(status_code=500, detail=response["error"])`.

### 3. Chat Completion (`POST /chat`)
- Protected by `Depends(require_jwt)`.
- `ChatRequest` accepts `integrations: list[str]` (default `[]`) in addition to `user_uuid`, `model`, `message`, and optional `chat_id`. `user_chat()` forwards the list to `chat_service()`, which forwards it to `groq_chat()`:

```text
POST /chat {user_uuid, model, message, chat_id?, integrations?}
  │
  ▼
main.py :: require_jwt()
  │
  ▼
main.py :: user_chat(request: ChatRequest)
  │
  ▼
chat/chat_service.py :: chat_service()
  ├── 1. Validate non-empty user_uuid, model, message and UUID(user_uuid)
  ├── 2. Query users: SELECT (created_at > NOW() - INTERVAL '24 hours') WHERE user_uuid = %s
  │      ├── Not found -> {success: False, error: "User not found."}
  │      └── Expired   -> {success: False, error: "Account expired. The 24-hour signup period has ended."}
  ├── 3. If chat_id is not None:
  │      ├── Validate UUID(chat_id)
  │      └── Query conversations WHERE chat_id = %s AND user_uuid = %s (400 if missing)
  ├── 4. If chat_id is None:
  │      └── chat/create_chat.py :: create_chat(user_uuid)
  │             └── INSERT INTO conversations (user_uuid) RETURNING chat_id, ...
  ├── 5. chat/get_history.py :: get_chat_history(user_uuid, chat_id)
  │      └── SELECT question, answer, model, created_at FROM messages ORDER BY created_at ASC
  ├── 6. LLM/groq_chat.py :: groq_chat(model, message, history, memory_context, integrations)
  │      ├── Prepend SYSTEM_PROMPT from LLM/prompt.py
  │      ├── Append memory context, alternating conversation history, and current user message
  │      ├── If integrations=[]: Groq SDK chat.completions.create(...)
  │      └── If integrations includes "hacker_news": bind the three Hacker News tools to ChatGroq;
  │             execute requested calls through LangGraph ToolNode, then send tool results to Groq
  ├── 7. chat/save_message.py :: save_message(user_uuid, chat_id, question, answer, model)
  │      ├── INSERT INTO messages (user_uuid, chat_id, question, answer, model)
  │      └── UPDATE conversations SET updated_at = NOW() WHERE chat_id = %s AND user_uuid = %s
  └── 8. Return {success: true, user_uuid, chat_id, question, answer, model, usage}
```

- If `chat_service()` returns `success: False`, `user_chat()` raises `HTTPException(status_code=400, detail=response["error"])`.

### 4. Chat History (`POST /chat/history`)
- Protected by `Depends(require_jwt)`.
- `user_chat_history(request: ChatHistoryRequest)` calls `chat_history(user_uuid, chat_id)` in `chat_Management/chat_history.py`.
- Validates `UUID(user_uuid)` and `UUID(chat_id)`, then delegates to `get_chat_history(user_uuid, chat_id)` in `chat/get_history.py`.
- Raises `HTTPException(400)` if `success` is `False`.

### 5. All User Conversations (`POST /chats`)
- Protected by `Depends(require_jwt)`.
- `user_all_chats(request: AllChatsRequest)` calls `get_all_chats(user_uuid)` in `chat_Management/get_all_chats.py`.
- Validates `UUID(user_uuid)` and queries `SELECT chat_id, title, created_at, updated_at FROM conversations WHERE user_uuid = %s ORDER BY updated_at DESC`.
- Raises `HTTPException(400)` if `success` is `False`.

---

## E. LLM and Hacker News Integration Flow

```mermaid
sequenceDiagram
    participant CS as chat_service.py
    participant GH as get_history.py
    participant GC as groq_chat.py
    participant P as prompt.py
    participant Groq as Groq API
    participant Tools as data/integration.py
    participant HN as data/hackerNews/HackerNews.py
    participant Algolia as Hacker News Algolia API
    participant Firebase as Hacker News Firebase API
    participant SM as save_message.py
    participant DB as PostgreSQL

    CS->>GH: get_chat_history(user_uuid, chat_id)
    GH->>DB: SELECT question, answer, model, created_at FROM messages ORDER BY created_at ASC
    DB-->>GH: chronological rows
    GH-->>CS: history list

    CS->>GC: groq_chat(model, message, history, memory_context, integrations)
    GC->>P: Load SYSTEM_PROMPT
    GC->>GC: Build system prompt, memory context, history, and current user message
    alt integrations is empty
        GC->>Groq: Groq SDK chat.completions.create(model, messages)
        Groq-->>GC: response content and usage
    else integrations contains hacker_news
        GC->>Tools: get_integration_tools()
        Tools-->>GC: search, fetch comments, and get more comments tools
        GC->>Groq: ChatGroq.bind_tools(tools).invoke(messages)
        Groq-->>GC: response with optional tool_calls
        opt Groq requests one or more tools
            GC->>HN: LangGraph ToolNode executes tool calls
            HN->>Algolia: Search stories by query/date filters
            Algolia-->>HN: Story search results
            HN->>Firebase: Fetch story item and comment items
            Firebase-->>HN: Story/comment JSON
            HN-->>GC: Cleaned tool results
            GC->>Groq: Invoke model with tool-call and tool-result messages
            Groq-->>GC: Final answer and usage
        end
    end
    GC-->>CS: {success: true, model, message, usage}

    CS->>SM: save_message(user_uuid, chat_id, question, answer, model)
    SM->>DB: INSERT INTO messages ...
    SM->>DB: UPDATE conversations SET updated_at = NOW()
    DB-->>SM: saved row
    SM-->>CS: {success: true, message: {...}}
```

`data/integration.py` defines the supported LangChain tools. `data/hackerNews/HackerNews.py` performs external requests: story search uses the Hacker News Algolia search API, while story details and comments use the Hacker News Firebase API. The integration selection is validated in `LLM/groq_chat.py`; currently the only supported identifier is `hacker_news`. This is Groq/LangChain tool calling, not an MCP protocol client or server. When no integration is selected, chat uses the existing Groq SDK completion path.

Search reads `HACKER_NEWS_SEARCH_API_URL` from configuration. The code constructs the Algolia search URL directly for search requests, while comment retrieval uses the fixed Firebase API base URL. Network/API failures are handled by the adapter and may return empty/`None` results; invalid date and pagination inputs raise `ValueError` and propagate through tool execution and chat service error handling.

### Standalone Model Verification Script (`test_groq_models.py`)
- Executed manually as a CLI script (`python test_groq_models.py`). Not imported or invoked by `main.py`.
- Reads `GROQ_API_KEY`, calls `client.models.list()`, filters active models, sends a minimal completion (`"Hi"`, `max_tokens=8`) to each model, and prints working model IDs suitable for configuring `GROQ_CHAT_MODELS`.

---

## F. Database Operations & Connection Handling

- Every database interaction opens a new connection via `auth/database.py :: get_db_connection()`, which calls `psycopg.connect(database_url)`. There is no connection pool.
- Modules wrap connections in `with get_db_connection() as conn:` and `with conn.cursor() as cursor:`, providing automatic transaction commit/rollback and connection closure.
- All queries use parameterized placeholders (`%s`) with tuple parameters.

---

## G. Error Handling Flow

```text
Inbound HTTP Request
  │
  ├── FastAPI Security Dependencies (require_basic_auth / require_jwt)
  │     └── Failure -> HTTP 401 Unauthorized (with WWW-Authenticate header)
  │
  ├── FastAPI / Pydantic Request Body Parsing
  │     └── Validation failure -> HTTP 422 Unprocessable Entity
  │
  └── Service Functions Return {success: False, error: "..."}
        ├── POST /token   -> HTTP 500 Internal Server Error
        ├── GET /models   -> HTTP 500 Internal Server Error
        ├── POST /login   -> HTTP 401 Unauthorized
        ├── POST /signup  -> HTTP 400 Bad Request
        ├── POST /chat    -> HTTP 400 Bad Request
        ├── POST /chat/history -> HTTP 400 Bad Request
        └── POST /chats   -> HTTP 400 Bad Request
```

Specific error conditions handled in service modules:
- `APIAuth/basic_auth.py`: Missing env config, empty credentials, `hmac.compare_digest` mismatch.
- `APIAuth/generate_jwt.py` & `verify_jwt.py`: Missing `JWT_SECRET`, `< 32` byte secret, non-`HS256` algorithm, `ExpiredSignatureError`, `InvalidSignatureError`, `InvalidTokenError`, `PyJWTError`, or revoked `jti`.
- `auth/signup.py`: Empty or `> 50` char username, `UniqueViolation` (`users_username_key`), `OperationalError`, `DataError`, `PsycopgError`.
- `auth/login.py`: Invalid UUID format, missing user, expired account (`created_at <= NOW() - INTERVAL '24 hours'`), `ConnectionError`, `PsycopgError`.
- `LLM/groq_connection.py` & `groq_chat.py`: Missing `GROQ_API_KEY` or `GROQ_CHAT_MODELS`, `AuthenticationError`, `RateLimitError`, `APIConnectionError`, `APIStatusError` (`groq_chat.py` also includes `"details": str(e)` in its internal return dict).
- `chat/chat_service.py`: Missing fields, invalid UUIDs, user not found, expired 24-hour account, unowned/missing `chat_id`, `psycopg.Error`.

---

## H. Background and Scheduled Processes

**None implemented.**
- Guest account expiration (24 hours) is evaluated dynamically in SQL queries (`created_at > NOW() - INTERVAL '24 hours'`).
- Single active JWT revocation occurs synchronously during `POST /token` via `ON CONFLICT (id) DO UPDATE` in `api_active_token`.

## MemPalace Long-Term Memory

`chat/chat_service.py :: chat_service()` performs memory retrieval after loading the current conversation history and before generating the Groq response. It calls `memory/retrieve.py :: retrieve_memories(user_uuid, query, n_results=5, min_similarity=0.50)`. Retrieval is scoped to the `user_<UUID>` wing and `conversations` room; candidates are filtered using `similarity = 1 - distance` and the 0.50 minimum. The resulting context is passed to `LLM/groq_chat.py :: groq_chat()` alongside the current chat history and prompt.

After the answer is persisted in the relational `messages` table, `chat_service()` calls `memory/store.py :: store_chat_exchange()` to file the user/assistant exchange in that user's wing and room. Each record includes the source chat ID and user/chat metadata. `memory/collection.py :: get_memory_collection()` caches collection initialization, loads `MempalaceConfig`, installs the custom provider from `memory/cloudflare_embeddings.py`, then opens the configured MemPalace backend. The adapter sends document and query batches to Cloudflare Workers AI and validates the number of returned vectors and the expected 768 dimensions.

Memory retrieval and storage are each wrapped in exception handling in `chat_service()`. Failures are logged and that memory operation is skipped, while chat generation and its normal response can continue. MemPalace storage is separate from the application's relational conversation and message tables.
