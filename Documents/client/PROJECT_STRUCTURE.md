# PROJECT_STRUCTURE.md — Monarch AI Bot (Client)

---

## A. Project Overview

| Field | Details |
|---|---|
| **Project Name** | Monarch AI Bot (Client) |
| **Project Purpose** | A responsive React single-page web application providing a conversational AI interface. Features guest user signup and login (24-hour expiration model), local session persistence, model discovery and selection, Markdown and syntax-highlighted code rendering, conversation thread navigation, and a profile control panel with an optional Hacker News integration toggle. |
| **Main Technologies** | React 19, Vite 8, Ant Design (`antd`), `@ant-design/icons`, `react-markdown`, `remark-gfm`, `rehype-highlight`, `highlight.js` styles |
| **High-Level Architecture** | Single-page application bootstrapped in `src/main.jsx` and orchestrated in `src/App.jsx`. Application state, `localStorage` persistence (`monarch_ai_session`), and API calls are centralized in `useAppState()` (`src/state.jsx`). Network requests are encapsulated in `src/ControlPanel/Account/auth.js` and `src/ChatArea/chatApi.js` using Bearer JWT headers and `AbortController` timeouts. |

---

## B. Complete Directory Structure

```text
client/
├── public/
│   └── monarch-logo.png — Static favicon referenced by index.html.
│
├── src/
│   ├── assets/
│   │   ├── monarch-logo.png — Sidebar brand logo.
│   │   ├── monarch-logo-transparent.png — Transparent brand logo displayed on AuthenticationScreen.
│   │   └── purple-landscape.svg — Static SVG asset.
│   │
│   ├── Auth/
│   │   ├── AuthenticationScreen.css — Stylesheet for full-screen split authentication card and particle canvas.
│   │   └── AuthenticationScreen.jsx
│   │       ├── NetworkBackground() — Interactive HTML5 2D canvas particle network with pointer hover glow and prefers-reduced-motion support.
│   │       │   ├── createNodes() — Generates 35–110 nodes with random positions, velocities, and radii based on viewport area.
│   │       │   ├── resizeCanvas() — Updates canvas pixel dimensions for devicePixelRatio (capped at 2) and regenerates nodes.
│   │       │   ├── drawNetwork() — Renders nodes, inter-node lines (distance < 155px), and cursor-reactive glow (distance < 230px).
│   │       │   ├── handleNetworkPointerMove() — Updates pointerRef coordinates from custom "auth-pointer-move" event.
│   │       │   ├── handleNetworkPointerLeave() — Clears pointerRef active state from custom "auth-pointer-leave" event.
│   │       │   └── animate() — requestAnimationFrame loop driving canvas animation when reduced motion is disabled.
│   │       ├── handlePointerMove() — Dispatches custom "auth-pointer-move" event with relative cursor coordinates to canvas.
│   │       ├── handlePointerLeave() — Dispatches custom "auth-pointer-leave" event to canvas.
│   │       └── AuthenticationScreen() — Renders full-screen container with NetworkBackground, brand panel, and form slot.
│   │
│   ├── ChatArea/
│   │   ├── chatApi.js
│   │   │   ├── sendChatMessage() — Dispatches POST /chat with user_uuid, model, message, optional chat_id, and integrations list (30s timeout).
│   │   │   └── getAvailableModels() — Dispatches GET /models to retrieve active Groq model options (30s timeout).
│   │   ├── ChatArea.css — Stylesheet for chat header, welcome cards, message bubbles, markdown blocks, and composer.
│   │   └── ChatArea.jsx
│   │       ├── handleMessageChange() — Updates local composer message state on TextArea change.
│   │       ├── handleSendMessage() — Validates trimmed input and state flags, calls onSend(), and clears input on success.
│   │       ├── handleKeyDown() — Submits message on Enter without Shift.
│   │       └── ChatArea() — Renders chat header, welcome suggestion grid or message stream (ReactMarkdown + remarkGfm + rehypeHighlight), model selector, and composer.
│   │
│   ├── ControlPanel/
│   │   ├── Account/
│   │   │   ├── Account.css — Stylesheet for login/signup form controls, UUID copy box, and alerts.
│   │   │   ├── Account.jsx
│   │   │   │   ├── handleSubmit() — Executes signup() or login() depending on active mode and invokes onAuthenticated().
│   │   │   │   ├── handleCopyUUID() — Copies generated userUUID to clipboard via navigator.clipboard.writeText().
│   │   │   │   ├── switchMode() — Toggles between "login" and "signup" modes and clears feedback state.
│   │   │   │   ├── handleKeyDown() — Submits form on Enter when required fields are populated.
│   │   │   │   └── Account() — Renders login/signup form, UUID copy container, alerts, and mode toggle link.
│   │   │   └── auth.js
│   │   │       ├── signup() — Dispatches POST /signup with pendingSignups deduplication and 15s timeout.
│   │   │       ├── login() — Dispatches POST /login with pendingLogins deduplication and 15s timeout.
│   │   │       ├── getAllChats() — Dispatches POST /chats with pendingChatRequests deduplication and 15s timeout.
│   │   │       └── getChatHistory() — Dispatches POST /chat/history with 15s timeout.
│   │   ├── ControlPanel.css — Stylesheet for collapsible right-hand profile settings drawer.
│   │   └── ControlPanel.jsx
│   │       ├── formatDateTime() — Formats ISO/Date values into Indian Standard Time ("en-IN", "Asia/Kolkata").
│   │       ├── getAccountExpiry() — Returns user.expires_at or computes created_at + 24 hours.
│   │       └── ControlPanel() — Collapsible right Sider (320px / 56px) showing profile details, calculated expiry, Hacker News toggle, and Logout button.
│   │
│   ├── Sidebar/
│   │   ├── Sidebar.css — Stylesheet for collapsible left conversation navigation drawer.
│   │   └── Sidebar.jsx
│   │       ├── formatChatDate() — Formats conversation updated_at timestamp using Intl.DateTimeFormat("en-IN").
│   │       ├── handleChatSelection() — Invokes onSelectChat(key) when a conversation menu item is clicked.
│   │       ├── handleNewChat() — Invokes onNewChat() to clear active conversation state.
│   │       └── Sidebar() — Collapsible left Sider (250px / 80px) with brand logo, New Chat button, sorted conversation Menu, and user badge.
│   │
│   ├── App.css — Global workspace layout styles.
│   ├── App.jsx
│   │   └── App() — Consumes useAppState() and switches between AuthenticationScreen/Account and the 3-column Ant Design Layout.
│   ├── index.css — Base resets, typography, and dark theme styles.
│   ├── main.jsx — Entry point mounting <App /> inside React <StrictMode> at #root.
│   └── state.jsx
│       ├── getSavedSession() — Reads and parses "monarch_ai_session" from localStorage.
│       ├── isAuthenticationError() — Returns true when error.status is 401 or 403.
│       └── useAppState() — Central state hook managing auth, conversations, chat history, sending state, model selection, and Hacker News integration state.
│           ├── handleSessionExpired() — Clears localStorage session and resets user and conversation states.
│           ├── handleAuthenticated() — Sets authenticated user state and resets active conversation lists/history.
│           ├── handleNewChat() — Resets selectedChatId to null and clears chatHistory/errors.
│           ├── handleSelectChat() — Updates selectedChatId to trigger history retrieval.
│           ├── handleSendMessage() — Sends prompt via sendChatMessage(), appends message pair, and refreshes getAllChats().
│           └── handleLogout() — Removes "monarch_ai_session", resets all user/chat states, and restores DEFAULT_MODEL.
│
├── .env — Local Vite environment configuration (ignored by git).
├── .gitignore — Excludes node_modules, dist, .env, logs, and editor files.
├── eslint.config.js — ESLint 10 flat configuration with react-hooks and react-refresh plugins.
├── index.html — HTML shell titled "Monarch AI" with /monarch-logo.png icon and #root mount point.
├── package.json — NPM metadata, scripts (dev, build, lint, preview), and dependencies.
├── package-lock.json — Pinned NPM dependency lockfile.
├── README.md — Default Vite + React template README.
└── vite.config.js — Vite configuration enabling @vitejs/plugin-react.
```

---

## C. Component Hierarchy and State Management

### Component Tree

```text
main.jsx (<StrictMode>)
└── App.jsx (useAppState)
    ├── [!user]
    │   └── AuthenticationScreen.jsx
    │       ├── NetworkBackground (Canvas 2D)
    │       └── Account.jsx (Login / Signup)
    │
    └── [user]
        └── Ant Design Layout (.workspace-layout)
            ├── Sidebar.jsx (width: 250px, collapsedWidth: 80px)
            ├── Content (.main-workspace)
            │   └── ChatArea.jsx (Header, Welcome/Messages, Model Select, TextArea Composer)
            └── ControlPanel.jsx (width: 320px, collapsedWidth: 56px, reverseArrow)
```

### Central State Hook (`useAppState()` in `src/state.jsx`)

- **Constants**:
  - `DEFAULT_MODEL = "openai/gpt-oss-20b"`
  - `SESSION_STORAGE_KEY = "monarch_ai_session"`
- **Exposed State & Derived Values**:
  - `user`, `conversations`, `selectedChatId`, `chatsLoading`, `chatsError`
  - `chatHistory`, `historyLoading`, `historyError`
  - `sending`, `sendingError`
  - `availableModels`, `selectedModel`, `setSelectedModel`, `modelsLoading`, `modelsError`
  - `hackerNewsEnabled`, `setHackerNewsEnabled` — Controls the optional Hacker News integration; defaults to `false` and is reset during logout/session transitions.
  - `selectedChatTitle` (uses `selectedConversation.title` or formats `updated_at` in `en-IN` date format)
- **Integration UI (`ControlPanel.jsx`)**: The Hacker News switch displays Enabled/Disabled state and calls the `onHackerNewsChange` prop (`setHackerNewsEnabled`) when toggled.
- **Exposed Handlers**:
  - `handleAuthenticated`, `handleNewChat`, `handleSelectChat`, `handleSendMessage`, `handleLogout`

---

## D. Frontend API Services

All HTTP requests set `Content-Type: application/json` and `Authorization: Bearer ${VITE_API_TOKEN}`.

### 1. Account & Thread Services (`src/ControlPanel/Account/auth.js`, 15s timeout)

| Function | HTTP Method | Endpoint | Request Body | Deduplication Map | Purpose |
|---|---|---|---|---|---|
| `signup(username, externalSignal)` | `POST` | `/signup` | `{ username }` | `pendingSignups` | Registers a new guest user. |
| `login(username, user_uuid, externalSignal)` | `POST` | `/login` | `{ username, user_uuid }` | `pendingLogins` | Authenticates an existing guest user. |
| `getAllChats(user_uuid, externalSignal)` | `POST` | `/chats` | `{ user_uuid }` | `pendingChatRequests` | Fetches all conversations for the user. |
| `getChatHistory(user_uuid, chat_id, externalSignal)` | `POST` | `/chat/history` | `{ user_uuid, chat_id }` | None | Fetches chronological messages for a conversation. |

### 2. Chat & Model Services (`src/ChatArea/chatApi.js`, 30s timeout)

| Function | HTTP Method | Endpoint | Request Body | Purpose |
|---|---|---|---|---|
| `sendChatMessage({ user_uuid, message, model, chat_id, integrations, externalSignal })` | `POST` | `/chat` | `{ user_uuid, model, message, integrations: string[], chat_id? }` | Sends a prompt and selected integrations to the backend and receives the LLM reply. `useAppState` sends `['hacker_news']` when enabled and `[]` when disabled. |
| `getAvailableModels(externalSignal)` | `GET` | `/models` | None | Retrieves active configured models from the backend. |

---

## E. Dependency Overview

### Runtime Dependencies (`client/package.json`)

| Package | Version | Purpose |
|---|---|---|
| `@ant-design/icons` | `^6.3.4` | Vector icons used across auth, sidebar, chat, and control panel components |
| `antd` | `^6.7.0` | UI components (`Layout`, `Menu`, `Button`, `Input`, `Select`, `Avatar`, `Alert`, `Tooltip`) |
| `highlight` | `^0.2.4` | Package dependency alongside `highlight.js/styles/github-dark.css` imported in `ChatArea.jsx` |
| `react` | `^19.3.1` | Core React UI library |
| `react-dom` | `^19.3.1` | React browser DOM renderer |
| `react-markdown` | `^10.1.0` | Renders assistant answers from Markdown safely |
| `rehype-highlight` | `^7.0.2` | Applies syntax highlighting classes to fenced code blocks |
| `remark-gfm` | `^4.0.1` | Adds GitHub Flavored Markdown support (tables, task lists, strikethrough, autolinks) |

### Development Dependencies (`client/package.json`)

| Package | Version | Purpose |
|---|---|---|
| `@eslint/js` | `^10.0.1` | Base ESLint JavaScript configuration |
| `@types/react` | `^19.3.0` | React TypeScript definitions |
| `@types/react-dom` | `^19.3.0` | React DOM TypeScript definitions |
| `@vitejs/plugin-react` | `^6.1.2` | Vite React fast refresh plugin |
| `eslint` | `^10.14.0` | Linting runner |
| `eslint-plugin-react-hooks` | `^7.1.1` | Enforces React Hooks rules |
| `eslint-plugin-react-refresh` | `^0.5.7` | Validates React Fast Refresh exports |
| `globals` | `^17.13.0` | Browser global definitions for ESLint |
| `vite` | `^8.3.6` | Frontend dev server and production bundler |

---

## F. Frontend Configuration and Environment Variables

Vite reads environment variables prefixed with `VITE_` via `import.meta.env`:

| Variable | Required | Used By | Purpose |
|---|---|---|---|
| `VITE_API_BASE_URL` | **Yes** | `auth.js`, `chatApi.js` | Base URL of the Monarch AI Bot backend API |
| `VITE_API_TOKEN` | **Yes** | `auth.js`, `chatApi.js` | Bearer JWT token sent in the `Authorization` header |

> **Security Note:** Variables prefixed with `VITE_` are embedded into the built client bundle at compile time. Never place backend secrets or private keys in `client/.env`.

## H. MemPalace Integration Boundary

MemPalace and its embedding provider are backend-only integrations. No client component, hook, dependency, API service, or environment variable was added for memory. The existing chat client contract remains `POST /chat`; memory retrieval and persistence are performed by the server as part of that endpoint's implementation.
