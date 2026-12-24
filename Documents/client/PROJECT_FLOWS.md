# PROJECT_FLOWS.md — Monarch AI Bot (Client)

---

## A. Application Overview

The Monarch AI Bot client is a React 19 single-page application bundled with Vite 8 and styled with Ant Design 6. There is no client-side URL router; view transitions between the authentication screen and the three-column workspace are driven by the `user` state inside `useAppState()` (`src/state.jsx`), while API requests are executed via `fetch` in `src/ControlPanel/Account/auth.js` and `src/ChatArea/chatApi.js`.

### High-Level Frontend Architecture Diagram

```mermaid
flowchart TD
    User["End User"] --> Browser["Web Browser"]
    Browser --> Main["main.jsx (StrictMode)"]
    Main --> App["App.jsx (View Switcher)"]
    App --> State["useAppState Hook (state.jsx)"]
    State <--> Storage[("localStorage<br/>'monarch_ai_session'")]

    App -->|"!user"| AuthView["AuthenticationScreen.jsx"]
    AuthView --> Canvas["NetworkBackground (Canvas 2D)"]
    AuthView --> Account["Account.jsx (Login / Signup)"]
    Account --> AuthAPI["auth.js"]

    App -->|"user exists"| Workspace["Ant Design Workspace Layout"]
    Workspace --> Sidebar["Sidebar.jsx"]
    Workspace --> ChatArea["ChatArea.jsx"]
    Workspace --> ControlPanel["ControlPanel.jsx"]

    Sidebar --> State
    ChatArea --> State
    ControlPanel --> State
    State --> AuthAPI
    State --> ChatAPI["chatApi.js"]

    AuthAPI -->|"HTTPS + Bearer JWT"| Backend["Backend REST API"]
    ChatAPI -->|"HTTPS + Bearer JWT"| Backend
```

`ControlPanel.jsx` exposes the Hacker News switch. `useAppState()` owns `hackerNewsEnabled` (initially `false`) and passes the state and setter through `App.jsx` to the panel. Toggling it changes the integrations sent with subsequent chat requests; the selection is not part of the persisted session object and is reset during logout/session transitions.

---

## B. Application Initialization and Session Restoration

1. `index.html` loads `/src/main.jsx`, which mounts `<App />` inside `<StrictMode>` at `#root`.
2. `App()` invokes `useAppState()`, which calls `getSavedSession()` once via `useState(getSavedSession)`:
   - Reads `localStorage.getItem("monarch_ai_session")`.
   - Restores `user`, `selectedChatId`, and `selectedModel` (defaulting `selectedModel` to `"openai/gpt-oss-20b"`).
3. `useAppState()` runs its mount `useEffect` to fetch available models via `getAvailableModels(controller.signal)`:
   - If the currently selected model is not in `response.models`, it falls back to `"openai/gpt-oss-20b"` (if available) or `allModels[0].id`.
4. Whenever `[user, selectedChatId, selectedModel]` changes, a `useEffect` persists the session object to `localStorage` (or removes `monarch_ai_session` when `user` is falsy).
5. When `user?.user_uuid` is present, a `useEffect` schedules `getAllChats(user.user_uuid, controller.signal)` inside `setTimeout(..., 0)` so React StrictMode's initial mount/unmount cycle resolves cleanly before firing the request.

```mermaid
sequenceDiagram
    participant Browser
    participant Main as main.jsx
    participant App as App.jsx
    participant Hook as useAppState (state.jsx)
    participant Storage as localStorage
    participant ChatAPI as chatApi.js
    participant AuthAPI as auth.js
    participant Backend as Backend API

    Browser->>Main: Load index.html & mount #root
    Main->>App: Render <App />
    App->>Hook: useAppState()
    Hook->>Storage: getSavedSession() reads 'monarch_ai_session'
    Storage-->>Hook: { user, selectedChatId, selectedModel } or {}

    par Mount Effect: Load Models
        Hook->>ChatAPI: getAvailableModels(signal)
        ChatAPI->>Backend: GET /models (Bearer JWT)
        Backend-->>ChatAPI: { success: true, models: [...] }
        ChatAPI-->>Hook: models array
        Hook->>Hook: Validate selectedModel or fallback
    and User Effect: Load Conversations (if user exists)
        opt user?.user_uuid present
            Hook->>AuthAPI: getAllChats(user.user_uuid, signal) (after setTimeout 0)
            AuthAPI->>Backend: POST /chats { user_uuid }
            Backend-->>AuthAPI: { success: true, conversations: [...] }
            AuthAPI-->>Hook: setConversations(...)
        end
    end

    alt !user
        App-->>Browser: Render <AuthenticationScreen><Account /></AuthenticationScreen>
    else user present
        App-->>Browser: Render Workspace Layout (Sidebar, ChatArea, ControlPanel)
    end
```

---

## C. Authentication Interface & Guest Auth Flows

### Interactive Particle Canvas (`AuthenticationScreen.jsx`)
- `NetworkBackground` initializes a 2D canvas sized to `screenRef.current` with `devicePixelRatio` capped at `2` and `35` to `110` nodes (`Math.floor(area / 14000)`).
- `AuthenticationScreen` handles `onPointerMove` and `onPointerLeave` by dispatching custom DOM events (`"auth-pointer-move"` and `"auth-pointer-leave"`) to `.auth-network-canvas`.
- Nodes connect to each other within `155px` and highlight toward the pointer within `230px`. Motion stops when `prefers-reduced-motion: reduce` matches.

### Guest Signup and Login (`Account.jsx` & `auth.js`)

```mermaid
sequenceDiagram
    participant User
    participant Account as Account.jsx
    participant AuthAPI as auth.js
    participant Backend as Backend API
    participant Hook as useAppState (state.jsx)

    Note over User,Backend: Guest Signup Mode
    User->>Account: Enter username & submit
    Account->>AuthAPI: signup(username)
    AuthAPI->>AuthAPI: Check pendingSignups map & 15s AbortController
    AuthAPI->>Backend: POST /signup { username } (Bearer JWT)
    alt Error (400 / Network / Timeout)
        Backend-->>AuthAPI: Error response
        AuthAPI-->>Account: Rejects with Error
        Account->>Account: Render <Alert type="error" />
    else 200 OK
        Backend-->>AuthAPI: { success: true, user: { user_uuid, username, created_at } }
        AuthAPI-->>Account: User object
        Account->>Account: Store userUUID, show UUID copy field & success alert
        User->>Account: Click Copy -> navigator.clipboard.writeText(userUUID)
    end

    Note over User,Backend: Guest Login Mode
    User->>Account: Enter username + userUUID & submit
    Account->>AuthAPI: login(username, userUUID)
    AuthAPI->>AuthAPI: Check pendingLogins map & 15s AbortController
    AuthAPI->>Backend: POST /login { username, user_uuid } (Bearer JWT)
    alt Error (401 Invalid or Expired >24h)
        Backend-->>AuthAPI: 401 Unauthorized
        AuthAPI-->>Account: Rejects with Error
        Account->>Account: Render <Alert type="error" />
    else 200 OK
        Backend-->>AuthAPI: { success: true, user: { user_uuid, username, created_at } }
        AuthAPI-->>Account: User object
        Account->>Hook: onAuthenticated(user) -> handleAuthenticated(user)
        Hook->>Hook: Update user state & persist to localStorage
    end
```

---

## D. Chat Interaction, Model Selection & Markdown Rendering

1. **Model Selection (`ChatArea.jsx` & `state.jsx`)**:
   - `ChatArea` maps `availableModels` to `<Select options={modelOptions} showSearch optionFilterProp="label" />`.
   - Selecting a model invokes `onModelChange` (`setSelectedModel`), which updates `localStorage`.
2. **Message Submission (`ChatArea.jsx` -> `state.jsx` -> `chatApi.js`)**:
   - Pressing `Enter` (without `Shift`) or clicking the Send button runs `handleSendMessage()` in `ChatArea.jsx`.
   - Guards prevent sending if `message.trim()` is empty or if `sending`, `loading`, `modelsLoading`, or `!selectedModel` is true.
   - `useAppState.handleSendMessage(message)` sets `sending = true` and calls `sendChatMessage({ user_uuid, chat_id, model, message, integrations })` (30s timeout). It sends `integrations: ["hacker_news"]` when the Control Panel switch is enabled, or `integrations: []` when disabled.
   - On success, `state.jsx` normalizes `chat_id` and `answer`, updates `selectedChatId` if a new conversation was created, appends `{ question, answer, model, created_at }` to `chatHistory`, and refreshes `getAllChats(currentUser.user_uuid)`.
   - `ChatArea.jsx` clears the `TextArea` only when `onSend()` does not return `false`.
3. **Markdown Rendering (`ChatArea.jsx`)**:
   - Assistant answers are rendered with `<ReactMarkdown remarkPlugins={[remarkGfm]} rehypePlugins={[rehypeHighlight]}>` using `highlight.js/styles/github-dark.css` and `target="_blank" rel="noopener noreferrer"` on links.

```mermaid
sequenceDiagram
    participant User
    participant ChatArea as ChatArea.jsx
    participant Hook as useAppState (state.jsx)
    participant ChatAPI as chatApi.js
    participant AuthAPI as auth.js
    participant Backend as Backend API

    User->>ChatArea: Type prompt & press Enter / click Send
    ChatArea->>Hook: onSend(cleanMessage) -> handleSendMessage(message)
    Hook->>Hook: Set sending = true, clear errors
    Hook->>ChatAPI: sendChatMessage({ user_uuid, chat_id, model, message, integrations })
    ChatAPI->>Backend: POST /chat with integrations (Bearer JWT, 30s timeout)

    alt HTTP 401 or 403
        Backend-->>ChatAPI: 401 / 403
        ChatAPI-->>Hook: Error with error.status
        Hook->>Hook: handleSessionExpired() clears localStorage & user
    else Other Error
        Backend-->>ChatAPI: Error response
        ChatAPI-->>Hook: Throws Error
        Hook->>Hook: Set sendingError, return false (input preserved)
    else 200 OK
        Backend-->>ChatAPI: { success, chat_id, question, answer, model, usage }
        ChatAPI-->>Hook: Response payload
        opt currentChatId !== returnedChatId
            Hook->>Hook: setSelectedChatId(returnedChatId)
        end
        Hook->>Hook: Append newMessage to chatHistory
        Hook->>AuthAPI: getAllChats(user_uuid)
        AuthAPI->>Backend: POST /chats { user_uuid }
        Backend-->>AuthAPI: Updated conversations
        AuthAPI-->>Hook: setConversations(conversations)
        Hook->>Hook: Set sending = false, return true
        ChatArea->>ChatArea: Clear TextArea & render Markdown reply
    end
```

### Optional Hacker News Integration Selection

1. The user toggles Hacker News in the right Control Panel (`ControlPanel.jsx`). The switch calls `onHackerNewsChange`, which is `setHackerNewsEnabled` from `useAppState()` passed by `App.jsx`.
2. On the next message, `useAppState.handleSendMessage()` places `['hacker_news']` in the request when enabled, otherwise it places an empty array. `chatApi.js :: sendChatMessage()` validates the value as an array of nonempty strings and serializes it in the JSON body for `POST /chat`.
3. The client does not retrieve Hacker News data itself. The backend conditionally exposes integration tools to Groq and returns the final assistant answer through the normal chat response; the client appends and renders that answer using the existing message flow.
4. The toggle state is local React state and is not stored in `monarch_ai_session`; after logout or a session transition it returns to the disabled default.

The server currently supports only the `hacker_news` identifier. This is an optional application integration carried in the existing chat request, not a separate client API endpoint or an MCP client implementation.

---

## E. Conversation Navigation & History Flow

- **Existing Conversation (`Sidebar.jsx`)**: Clicking a menu item calls `handleSelectChat(key)`. `useAppState` detects `selectedChatId` changes in a `useEffect`, sets `historyLoading = true`, and calls `getChatHistory(user.user_uuid, selectedChatId, controller.signal)` (`POST /chat/history`).
- **New Conversation (`Sidebar.jsx`)**: Clicking `New Chat` calls `handleNewChat()`, resetting `selectedChatId = null` and `chatHistory = []`. When both `!chatTitle` and `messages.length === 0`, `ChatArea` renders the welcome screen with four static suggestion cards.

---

## F. Logout and Session Expiration Handling

- **Manual Logout (`ControlPanel.jsx` -> `state.jsx`)**: Clicking `Logout` calls `handleLogout()`, removing `monarch_ai_session` from `localStorage`, clearing `user`, `conversations`, `selectedChatId`, `chatHistory`, and errors, and resetting `selectedModel` to `"openai/gpt-oss-20b"`.
- **Automatic Session Expiration (`state.jsx`)**: If `getAllChats`, `getChatHistory`, or `sendChatMessage` fails with HTTP `401` or `403` (`isAuthenticationError(error)`), `handleSessionExpired()` removes `monarch_ai_session` and resets `user` to `null`, returning the UI to `<AuthenticationScreen>`.

---

## G. Error Handling and Loading States

| Scenario | Source / Trigger | Client Handling | UI Presentation |
|---|---|---|---|
| **Missing Env Config** | `!API_BASE_URL \|\| !API_TOKEN` in `auth.js` / `chatApi.js` | Throws `"API configuration is missing"` | Alert in `Account.jsx` or error banner in `ChatArea.jsx` |
| **Duplicate In-Flight Auth/Chats** | `pendingSignups`, `pendingLogins`, `pendingChatRequests` Maps | Immediately rejects with `"is already in progress"` | Prevents duplicate concurrent submissions |
| **Request Timeout** | `AbortController` (`15s` in `auth.js`, `30s` in `chatApi.js`) | Throws `"request timed out"` | Error alert or message banner |
| **401 / 403 on Workspace Calls** | `isAuthenticationError(error)` in `state.jsx` | Invokes `handleSessionExpired()` | Clears session and returns to login screen |
| **Model Fetch Failure** | `getAvailableModels()` error in `state.jsx` | Sets `modelsError`, disables `<Select>` | Displays `modelsError` under model selector |
| **Loading States** | `chatsLoading`, `historyLoading`, `sending`, `modelsLoading` | Disables conflicting actions and inputs | Shows `"Loading conversations..."`, `"Loading conversation..."`, `"Monarch AI is thinking..."`, or `"Loading models..."` |

## H. MemPalace Integration Boundary

MemPalace is integrated on the server only. The client uses the existing `POST /chat` endpoint through `sendChatMessage()` and renders the returned answer normally; it does not call MemPalace or manage memory state. The request may also include the optional `integrations` field described above. The backend retrieves relevant user-scoped memories before the Groq completion and stores the completed exchange after the relational message save. Memory retrieval or storage failures are handled server-side and do not change the client API contract.
