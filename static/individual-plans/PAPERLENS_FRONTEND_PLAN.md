# PaperLens Frontend — Complete Implementation Plan

> **Goal**: Build a production-grade React frontend for PaperLens, from zero React knowledge to a fully deployed chat-first research UI connected to the FastAPI backend.
>
> This plan is designed for a **React beginner**. Each week introduces the React concepts needed, then applies them to build real PaperLens features.

---

## Table of Contents

1. [Project Overview & Architecture](#1-project-overview--architecture)
2. [Technology Stack](#2-technology-stack)
3. [Prerequisites & Environment Setup](#3-prerequisites--environment-setup)
4. [Week 1 — React Foundations & Project Shell](#4-week-1--react-foundations--project-shell)
5. [Week 2 — API Integration & Health Dashboard](#5-week-2--api-integration--health-dashboard)
6. [Week 3 — Search Interface](#6-week-3--search-interface)
7. [Week 4 — Chat Interface & Streaming](#7-week-4--chat-interface--streaming)
8. [Week 5 — Routing, Agent Mode & Synthesis](#8-week-5--routing-agent-mode--synthesis)
9. [Week 6 — Production Polish & Deployment](#9-week-6--production-polish--deployment)
10. [Testing Strategy](#10-testing-strategy)
11. [React Concepts Reference](#11-react-concepts-reference)

---

## 1. Project Overview & Architecture

### What the Frontend Does

The React frontend is the **primary user interface** for PaperLens. It replaces the planned Gradio UI as the production-grade interface while Gradio coexists as a lightweight developer UI.

The frontend:
- Displays **system health** (database, OpenSearch, Ollama status)
- Provides a **search interface** for finding papers (BM25 + hybrid search)
- Offers a **chat interface** for asking research questions with streaming LLM responses
- Shows **source citations** linked to Semantic Scholar paper pages
- Supports **agent mode** that displays the LangGraph reasoning trace
- Enables **multi-paper synthesis** with contradiction detection visualization
- Displays **research memory** from prior sessions

### UI Layout — Chat-First with Dashboard

```
┌──────────────────────────────────────────────────────────┐
│  Navbar  [PaperLens Logo]  [Search] [Chat] [Synthesis]   │
│          [Health]                        [⚙ Settings]    │
├────────────┬─────────────────────────────────────────────┤
│            │                                             │
│  Sidebar   │              Main Content                   │
│            │                                             │
│  - Recent  │   ┌─────────────────────────────────────┐   │
│    queries │   │                                     │   │
│            │   │     (Page content changes by         │   │
│  - Memory  │   │      route: Chat, Search,           │   │
│    cards   │   │      Synthesis, Health)              │   │
│            │   │                                     │   │
│  - Filters │   │                                     │   │
│            │   └─────────────────────────────────────┘   │
│            │                                             │
├────────────┴─────────────────────────────────────────────┤
│  Status Bar  [Ollama: ● Online]  [DB: ● Healthy]        │
└──────────────────────────────────────────────────────────┘
```

### Component Architecture

```
App
├── SettingsProvider (Context)
│   ├── Layout
│   │   ├── Navbar
│   │   │   └── NavLink (×N)
│   │   ├── Sidebar
│   │   │   ├── RecentQueries
│   │   │   ├── MemoryCards (Week 5)
│   │   │   └── FilterPanel (Search page)
│   │   ├── MainContent (Router Outlet)
│   │   │   ├── HomePage
│   │   │   ├── SearchPage
│   │   │   │   ├── SearchBar
│   │   │   │   ├── SearchResults
│   │   │   │   │   └── PaperCard (×N)
│   │   │   │   └── Pagination
│   │   │   ├── ChatPage
│   │   │   │   ├── ChatPanel
│   │   │   │   │   ├── ChatMessage (×N)
│   │   │   │   │   │   └── SourceCard (×N)
│   │   │   │   │   └── StreamingIndicator
│   │   │   │   └── ChatInput
│   │   │   ├── SynthesisPage (Week 5)
│   │   │   │   ├── SynthesisForm
│   │   │   │   ├── SynthesisResult
│   │   │   │   │   ├── FindingsList
│   │   │   │   │   └── ContradictionCard (×N)
│   │   │   │   └── ReasoningTrace (agent mode)
│   │   │   └── HealthPage
│   │   │       └── HealthDashboard
│   │   │           └── ServiceStatusCard (×N)
│   │   └── StatusBar
│   └── ErrorBoundary (Week 6)
```

### Backend API Endpoints Consumed

| Endpoint | Method | Frontend Feature | Backend Week |
|----------|--------|-----------------|--------------|
| `/api/v1/health` | GET | Health dashboard, status bar | Week 1 |
| `/api/v1/search` | POST | Search page (BM25) | Week 3 |
| `/api/v1/hybrid-search` | POST | Search page (hybrid toggle) | Week 4 |
| `/api/v1/ask` | POST | Chat page (non-streaming) | Week 5 |
| `/api/v1/stream` | POST | Chat page (SSE streaming) | Week 5 |
| `/api/v1/ask-agent` | POST | Agent mode chat | Week 7 |
| `/api/v1/synthesize` | POST | Synthesis page | Week 8 |
| `/api/v1/memory` | GET | Memory sidebar | Week 8 |

### Key Design Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| **Vite + React** | SPA, no SSR | Simpler for learning; PaperLens is a tool, not a content site — no SEO needed |
| **JavaScript (not TypeScript)** | Lower barrier | User is a React beginner; JS removes the TS learning overhead |
| **Tailwind CSS** | Utility-first styling | No CSS files to manage, rapid prototyping, excellent docs |
| **fetch (not axios)** | Built-in browser API | Zero dependencies, teaches fundamentals, sufficient for this project |
| **React Context (not Redux)** | Lightweight state | Only 2-3 pieces of global state (settings, theme); Context is enough |
| **React Router v7** | Client-side routing | Industry standard, mature, good docs |
| **Vitest + RTL** | Testing | Native Vite integration, fast, React Testing Library promotes good patterns |
| **npm** | Package manager | Most tutorials use it, simplest for beginners |
| **Inside PaperLens repo** | `frontend/` directory | Single repo, one Docker context, simpler deployment |
| **Nginx in Docker** | Production serving | Serves static build, proxies `/api` to FastAPI — standard pattern |

### Frontend vs Gradio — Coexistence

| Aspect | Gradio UI | React Frontend |
|--------|-----------|----------------|
| **Purpose** | Quick developer/demo interface | Production user interface |
| **Port** | 7860 | 3000 (dev) / 80 (Docker) |
| **Features** | Chat + model selector only | Full app: search, chat, synthesis, memory |
| **When to use** | Backend dev testing, quick demos | User-facing usage, portfolio showcase |
| **Maintenance** | Minimal (auto-generated) | Full ownership |

---

## 2. Technology Stack

### Core

| Technology | Version | Purpose |
|------------|---------|---------|
| React | 19 | UI library |
| Vite | 6+ | Build tool & dev server |
| JavaScript | ES2022+ | Language (no TypeScript) |
| React Router | 7 | Client-side routing |
| Tailwind CSS | 4 | Utility-first styling |

### Dev Tools

| Tool | Purpose |
|------|---------|
| Vitest | Unit test runner (Vite-native) |
| React Testing Library | Component testing (DOM-based) |
| jsdom | Browser environment for tests |
| ESLint | Linting (via `eslint-plugin-react`) |
| Prettier | Code formatting |

### Infrastructure

| Tool | Purpose |
|------|---------|
| Nginx | Serve static build + reverse proxy to API |
| Docker | Container for production deployment |
| Docker Compose | Orchestrate with backend services |

---

## 3. Prerequisites & Environment Setup

### Required Tools
- **Node.js 22 LTS** (or latest LTS): https://nodejs.org/
- **npm** (ships with Node.js)
- **Docker Desktop** (already installed for backend)
- **VS Code** with these extensions:
  - ES7+ React/Redux/React-Native snippets
  - Tailwind CSS IntelliSense
  - Prettier - Code Formatter
  - ESLint

### Verify Installation

```bash
node --version    # Should show v22.x.x or similar
npm --version     # Should show 10.x.x or similar
```

---

## 4. Week 1 — React Foundations & Project Shell

> **Goal**: Understand JSX, components, and props. Build the static layout shell (Navbar, Sidebar, Main Content) with Tailwind CSS. No API calls yet — pure UI structure.
>
> **Backend dependency**: None (this week is frontend-only)

### React Concepts Introduced This Week

| Concept | What It Is | Why You Need It |
|---------|-----------|-----------------|
| **JSX** | HTML-like syntax in JavaScript. `<div className="...">` compiles to `React.createElement()` calls. | Every React component returns JSX |
| **Components** | Functions that return JSX. The building blocks of React UIs. A component = a reusable piece of UI. | Break the UI into composable parts |
| **Props** | Arguments passed to components: `<Navbar title="PaperLens" />`. Props are **read-only** — a component never modifies its own props. | Pass data from parent to child |
| **Children** | Special prop: content between opening/closing tags. `<Layout>{children}</Layout>` | Compose components by nesting |
| **Import/Export** | ES modules: `export default function Navbar()` and `import Navbar from './Navbar'` | Organize code across files |
| **className** | JSX uses `className` instead of HTML's `class` (because `class` is a reserved word in JS). | Apply CSS/Tailwind classes |

### Step-by-Step Coding Order

#### Step 1.1: Create the Vite Project

Run these commands from the PaperLens root directory:

```bash
npm create vite@latest frontend -- --template react
cd frontend
npm install
```

This creates:
```
frontend/
├── index.html           # Entry HTML file (Vite uses this as the entry point)
├── package.json         # Dependencies & scripts
├── vite.config.js       # Vite configuration
├── public/              # Static assets (favicon, images)
├── src/
│   ├── main.jsx         # React entry point — renders <App /> into the DOM
│   ├── App.jsx          # Root component
│   ├── App.css          # (delete this — we'll use Tailwind)
│   └── index.css        # (replace with Tailwind directives)
└── eslint.config.js     # ESLint configuration
```

Verify it works:
```bash
npm run dev
# Opens http://localhost:5173 with the Vite + React starter page
```

#### Step 1.2: Install Tailwind CSS

```bash
npm install tailwindcss @tailwindcss/vite
```

**Key concept: Tailwind v4 uses CSS-first configuration.** No `tailwind.config.js` needed. You import Tailwind directly in your CSS file.

**Configure Vite** — edit `vite.config.js`:
```js
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

export default defineConfig({
  plugins: [react(), tailwindcss()],
});
```

**Replace `src/index.css`** with:
```css
@import "tailwindcss";
```

That's it — Tailwind is ready. All utility classes (`bg-gray-900`, `flex`, `p-4`, etc.) now work in any component.

**Clean up**: Delete `src/App.css`. Remove its import from `App.jsx`.

#### Step 1.3: Create the Folder Structure

```bash
# From frontend/ directory
mkdir -p src/{api,components/{layout,health,search,chat,agent,synthesis,memory,common},context,hooks,pages,utils,styles}
mkdir -p tests/{components,hooks}
```

Target structure:
```
frontend/src/
├── main.jsx                    # Entry point
├── App.jsx                     # Root component with Router
├── api/                        # API client functions
│   └── client.js               # Base fetch wrapper
├── components/                 # Reusable UI components
│   ├── layout/                 # App shell: Navbar, Sidebar, Layout
│   ├── health/                 # Health dashboard components
│   ├── search/                 # Search page components
│   ├── chat/                   # Chat interface components
│   ├── agent/                  # Agent mode components
│   ├── synthesis/              # Synthesis page components
│   ├── memory/                 # Memory sidebar components
│   └── common/                 # Shared: buttons, spinners, badges
├── context/                    # React Context providers
├── hooks/                      # Custom hooks
├── pages/                      # Route-level page components
├── utils/                      # Constants, formatters, helpers
└── styles/                     # Global styles (index.css)
```

Move `src/index.css` to `src/styles/index.css` and update the import in `main.jsx`.

#### Step 1.4: `src/utils/constants.js` — Application Constants

```
File: frontend/src/utils/constants.js
```

**What to define:**
- `API_BASE_URL` — reads from `import.meta.env.VITE_API_URL` with fallback to `http://localhost:8585`
- `APP_NAME` — `"PaperLens"`
- `NAV_LINKS` — array of `{ label, path, icon }` for navigation:
  - `{ label: "Chat", path: "/", icon: "💬" }`
  - `{ label: "Search", path: "/search", icon: "🔍" }`
  - `{ label: "Synthesis", path: "/synthesis", icon: "🧬" }`
  - `{ label: "Health", path: "/health", icon: "🏥" }`

**React concept — Environment variables in Vite:**
- Vite exposes env vars via `import.meta.env`
- Only variables prefixed with `VITE_` are exposed to client code (security measure)
- Define them in `frontend/.env` → `VITE_API_URL=http://localhost:8585`

#### Step 1.5: `frontend/.env.example` — Frontend Environment Template

```
File: frontend/.env.example
```

**What to define:**
- `VITE_API_URL=http://localhost:8585` — Backend API base URL
- `VITE_APP_TITLE=PaperLens` — App title (optional, for customization)

Copy to `.env` for local development. Add `.env` to `.gitignore`.

#### Step 1.6: `src/components/common/LoadingSpinner.jsx` — First Component

```
File: frontend/src/components/common/LoadingSpinner.jsx
```

**What to implement:**
- A simple function component that returns a spinning SVG or animated div
- Accept `size` prop (default: `"md"`) — maps to Tailwind `h-*` / `w-*` classes
- Accept `className` prop for additional Tailwind classes

**React concept — Your first component:**
```jsx
// A component is just a function that returns JSX
function LoadingSpinner({ size = "md" }) {
  // Props are destructured from the first argument
  // The function MUST return JSX (or null)
  return <div className={`animate-spin ...`}>...</div>;
}

// Default export = this is the "main thing" this file provides
export default LoadingSpinner;
```

**Key rules of JSX:**
1. Must return a **single root element** (or use `<>...</>` fragments)
2. Use `className` not `class`
3. Use `{}` for JavaScript expressions: `<div className={variable}>`
4. Self-closing tags must end with `/>`: `<img />`, `<input />`
5. All tags must be closed: `<br />` not `<br>`

#### Step 1.7: `src/components/common/ErrorMessage.jsx` — Error Display

```
File: frontend/src/components/common/ErrorMessage.jsx
```

**What to implement:**
- Accept `message` prop (string) and optional `onRetry` prop (function)
- Show a red-tinted alert box with the error message
- If `onRetry` is provided, show a "Retry" button that calls it when clicked

**React concept — Event handlers:**
```jsx
// onClick takes a function reference, NOT a function call
<button onClick={onRetry}>Retry</button>    // ✅ correct
<button onClick={onRetry()}>Retry</button>  // ❌ calls immediately on render!
```

#### Step 1.8: `src/components/common/Badge.jsx` — Status Badge

```
File: frontend/src/components/common/Badge.jsx
```

**What to implement:**
- Accept `label` (string) and `variant` (string: `"success"`, `"warning"`, `"error"`, `"info"`)
- Map variant to Tailwind color classes (green, yellow, red, blue)
- Render a small rounded pill with the label text

**React concept — Conditional class mapping:**
```jsx
const variantClasses = {
  success: "bg-green-100 text-green-800",
  error: "bg-red-100 text-red-800",
  // ...
};
// Use: className={variantClasses[variant]}
```

#### Step 1.9: `src/components/layout/Navbar.jsx` — Top Navigation Bar

```
File: frontend/src/components/layout/Navbar.jsx
```

**What to implement:**
- Fixed top bar with the PaperLens logo/name on the left
- Navigation links from `NAV_LINKS` constant (import from utils/constants)
- Settings gear icon on the right (just a placeholder button for now)
- Tailwind: `bg-gray-900 text-white` dark navbar

**Props:** None initially (reads from constants). Later (Week 5) it will receive settings from Context.

**React concept — Rendering lists:**
```jsx
// Use .map() to render arrays of components
// Every item in a list MUST have a unique `key` prop
{NAV_LINKS.map((link) => (
  <a key={link.path} href={link.path}>
    {link.icon} {link.label}
  </a>
))}
```

**Important:** `key` helps React track which items changed. Use a unique identifier (path, id), never the array index.

#### Step 1.10: `src/components/layout/Sidebar.jsx` — Left Sidebar

```
File: frontend/src/components/layout/Sidebar.jsx
```

**What to implement:**
- Fixed left sidebar (240px wide)
- "Recent Queries" section header (empty list placeholder)
- "Research Memory" section header (empty list placeholder)
- Tailwind: `bg-gray-50 border-r` light sidebar with border

**Props:**
- `children` — so pages can inject page-specific sidebar content (filters, etc.)

**React concept — Children prop:**
```jsx
function Sidebar({ children }) {
  return (
    <aside className="w-60 bg-gray-50 border-r ...">
      <h3>Recent Queries</h3>
      {/* Static placeholder for now */}
      <p className="text-gray-400 text-sm">No recent queries</p>

      {/* Page-specific content injected here */}
      {children}
    </aside>
  );
}
```

#### Step 1.11: `src/components/layout/StatusBar.jsx` — Bottom Status Bar

```
File: frontend/src/components/layout/StatusBar.jsx
```

**What to implement:**
- Thin bar fixed at the bottom
- Service status indicators (static placeholders for now): Database, OpenSearch, Ollama
- Each shows a colored dot (green/red) + service name
- All show gray "Unknown" status initially — Week 2 will make them live

**Props:**
- `services` — object with service names and statuses (default to empty/unknown)

#### Step 1.12: `src/components/layout/Layout.jsx` — Shell Composition

```
File: frontend/src/components/layout/Layout.jsx
```

**What to implement:**
- Composes Navbar + Sidebar + Main Content + StatusBar into the app shell
- Main content area uses CSS Grid or Flexbox via Tailwind
- Accept `children` prop for the main content area
- Optional `sidebarContent` prop for page-specific sidebar sections

**React concept — Composition over inheritance:**
React doesn't use class inheritance for UI composition. Instead, you **compose** components by nesting them and passing children:

```jsx
function Layout({ children, sidebarContent }) {
  return (
    <div className="flex flex-col h-screen">
      <Navbar />
      <div className="flex flex-1 overflow-hidden">
        <Sidebar>{sidebarContent}</Sidebar>
        <main className="flex-1 overflow-auto p-6">
          {children}
        </main>
      </div>
      <StatusBar />
    </div>
  );
}
```

#### Step 1.13: `src/pages/HomePage.jsx` — Landing Page

```
File: frontend/src/pages/HomePage.jsx
```

**What to implement:**
- Welcome message: "Welcome to PaperLens"
- Brief description of what the app does
- Quick-action cards: "Search Papers", "Ask a Question", "Synthesize Findings"
- Each card is a clickable div (static links for now — routing comes in Week 5)

**This is the first "page" component** — a larger component that represents a full page view. Pages compose smaller components and are rendered by the router.

#### Step 1.14: `src/pages/HealthPage.jsx` — Health Page (Static)

```
File: frontend/src/pages/HealthPage.jsx
```

**What to implement:**
- Static placeholder with title "System Health"
- 3 service cards (Database, OpenSearch, Ollama) showing "Checking..." status
- Will become dynamic in Week 2 when we add API calls

#### Step 1.15: `src/App.jsx` — Root Component

```
File: frontend/src/App.jsx
```

**What to implement:**
- Import Layout and all page components
- For now (no router yet), just render `<Layout><HomePage /></Layout>`
- We'll add React Router in Week 5

```jsx
import Layout from "./components/layout/Layout";
import HomePage from "./pages/HomePage";

function App() {
  return (
    <Layout>
      <HomePage />
    </Layout>
  );
}

export default App;
```

#### Step 1.16: `src/main.jsx` — Entry Point

```
File: frontend/src/main.jsx
```

**What to implement:**
- Import React and ReactDOM
- Import `./styles/index.css` (Tailwind)
- Import App
- Render App into the `#root` div

**React concept — How React mounts:**
```jsx
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import App from "./App";
import "./styles/index.css";

// React takes over the #root div in index.html
createRoot(document.getElementById("root")).render(
  <StrictMode>
    <App />
  </StrictMode>
);
```

`StrictMode` runs components twice in development to catch bugs. It doesn't affect production.

#### Step 1.17: Verify Everything Works

```bash
cd frontend
npm run dev
# Should see: Navbar (dark), Sidebar (light), HomePage content, StatusBar
```

### Week 1 Output

At the end of Week 1, you have:
- A working Vite + React project inside `PaperLens/frontend/`
- Tailwind CSS configured and styling all components
- Complete layout shell (Navbar, Sidebar, Main Content, StatusBar)
- Static pages (Home, Health placeholder)
- Reusable common components (LoadingSpinner, ErrorMessage, Badge)
- Clean folder structure ready for API integration

**No API calls yet.** Everything is static. Week 2 brings the data to life.

---

## 5. Week 2 — API Integration & Health Dashboard

> **Goal**: Learn `useState` and `useEffect`. Build the API client layer. Make the health dashboard live by calling `/api/v1/health`. Handle loading and error states.
>
> **Backend dependency**: Backend Week 1 (health endpoint must be running)

### React Concepts Introduced This Week

| Concept | What It Is | Why You Need It |
|---------|-----------|-----------------|
| **useState** | `const [value, setValue] = useState(initialValue)` — gives a component memory. When you call `setValue(newValue)`, React re-renders the component with the new value. | Store API responses, loading flags, error messages |
| **useEffect** | `useEffect(() => { ... }, [deps])` — runs side effects (API calls, timers, subscriptions) after render. The dependency array `[deps]` controls when it re-runs. | Fetch data when component mounts |
| **Async/Await in React** | You can't make `useEffect`'s callback `async` directly. Instead, define an async function inside it and call it. | API calls are asynchronous |
| **Conditional rendering** | `{isLoading ? <Spinner /> : <Data />}` — render different UI based on state. | Show loading/error/data states |
| **Lifting state up** | When siblings need the same data, move the state to their nearest common parent and pass it down as props. | StatusBar + HealthDashboard both need health data |

### Step-by-Step Coding Order

#### Step 2.1: `src/api/client.js` — Base API Client

```
File: frontend/src/api/client.js
```

**What to implement:**
- `API_BASE_URL` from `import.meta.env.VITE_API_URL` (with fallback)
- `async function apiGet(endpoint)` — wrapper around `fetch()` for GET requests:
  - Prepends base URL
  - Sets `Content-Type: application/json`
  - Checks `response.ok`, throws on HTTP errors
  - Parses and returns JSON
- `async function apiPost(endpoint, body)` — same for POST requests
- Both should throw errors with the HTTP status + response body for debugging

**Design pattern — Centralized API client:**
Every API call goes through these functions. This means:
- Base URL is configured once
- Error handling is consistent
- Headers are set once
- Easy to add auth tokens later

```js
const API_BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8585";

export async function apiGet(endpoint) {
  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    headers: { "Content-Type": "application/json" },
  });

  if (!response.ok) {
    const error = await response.text();
    throw new Error(`API ${response.status}: ${error}`);
  }

  return response.json();
}
```

#### Step 2.2: `src/api/health.js` — Health API Functions

```
File: frontend/src/api/health.js
```

**What to implement:**
- `async function fetchHealth()` — calls `apiGet("/api/v1/health")` and returns the response
- This is a thin wrapper, but it keeps API endpoint details out of components

**Why separate API files per feature?**
- Components don't know about URLs or HTTP methods
- If the backend endpoint changes, you update one file
- Easy to mock in tests

#### Step 2.3: `src/components/health/ServiceStatusCard.jsx` — Single Service Card

```
File: frontend/src/components/health/ServiceStatusCard.jsx
```

**What to implement:**
- Accept props: `name` (string), `status` ("healthy" | "unhealthy" | "unknown"), `message` (string, optional)
- Show service name, a colored status dot, and the status text
- Use the Badge component for status display
- Tailwind card styling: `bg-white rounded-lg shadow p-4`

#### Step 2.4: `src/components/health/HealthDashboard.jsx` — Health Dashboard

```
File: frontend/src/components/health/HealthDashboard.jsx
```

**What to implement:**
- Accept props: `healthData` (object from API), `isLoading` (boolean), `error` (string or null)
- If loading → show LoadingSpinner
- If error → show ErrorMessage with retry
- If data → render a ServiceStatusCard for each service in `healthData.services`
- Also show app version and environment from the health response

**React concept — Conditional rendering patterns:**
```jsx
function HealthDashboard({ healthData, isLoading, error, onRetry }) {
  // Pattern 1: Early return
  if (isLoading) return <LoadingSpinner />;
  if (error) return <ErrorMessage message={error} onRetry={onRetry} />;

  // Pattern 2: Ternary in JSX
  return (
    <div>
      <h1>System Health</h1>
      <p>Status: {healthData.status === "healthy" ? "All Systems Go" : "Issues Detected"}</p>
      {/* Pattern 3: Map over data */}
      {Object.entries(healthData.services).map(([name, info]) => (
        <ServiceStatusCard key={name} name={name} status={info.status} message={info.message} />
      ))}
    </div>
  );
}
```

#### Step 2.5: `src/pages/HealthPage.jsx` — Make It Live (Rewrite)

```
File: frontend/src/pages/HealthPage.jsx (rewrite from Week 1 static version)
```

**What to implement:**
- Use `useState` to hold: `healthData`, `isLoading`, `error`
- Use `useEffect` to fetch health data on mount
- Pass state down to HealthDashboard as props
- Implement a `handleRetry` function that re-fetches

**React concept — The useState + useEffect pattern for data fetching:**
```jsx
import { useState, useEffect } from "react";
import { fetchHealth } from "../api/health";
import HealthDashboard from "../components/health/HealthDashboard";

function HealthPage() {
  // State: three pieces of state for the async data lifecycle
  const [healthData, setHealthData] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);

  // Effect: runs after first render (empty dependency array = "on mount")
  useEffect(() => {
    // Can't make the effect callback async, so define an inner function
    async function loadHealth() {
      try {
        setIsLoading(true);
        setError(null);
        const data = await fetchHealth();
        setHealthData(data);
      } catch (err) {
        setError(err.message);
      } finally {
        setIsLoading(false);
      }
    }

    loadHealth();
  }, []); // ← Empty array = run once on mount

  function handleRetry() {
    // Reset and re-fetch by calling the same logic
    // But we can't call loadHealth() — it's inside useEffect's closure
    // Solution: extract to a shared function or use a state trigger
    setHealthData(null);
    setError(null);
    setIsLoading(true);
    fetchHealth()
      .then(setHealthData)
      .catch((err) => setError(err.message))
      .finally(() => setIsLoading(false));
  }

  return (
    <HealthDashboard
      healthData={healthData}
      isLoading={isLoading}
      error={error}
      onRetry={handleRetry}
    />
  );
}

export default HealthPage;
```

**Critical `useEffect` rules:**
1. **Empty `[]`** → runs once after first render (like "componentDidMount")
2. **`[var1, var2]`** → runs when any listed variable changes
3. **No array** → runs after EVERY render (usually a bug — avoid this)
4. **Return a cleanup function** for subscriptions/timers

#### Step 2.6: `src/components/layout/StatusBar.jsx` — Live Status (Update)

```
File: frontend/src/components/layout/StatusBar.jsx (update from Week 1)
```

**What to update:**
- Accept `services` prop (from health data) instead of static values
- Show live colored dots for each service

#### Step 2.7: Wire Status Data Through Layout

**The challenge:** Both `HealthPage` and `StatusBar` need health data, but they're at different levels of the component tree.

**Solution (for now):** Lift state up to `App.jsx`. Fetch health data there and pass it down to both Layout (for StatusBar) and HealthPage.

Later (Week 5), we'll use React Context for this — but for now, prop drilling teaches the concept.

```
File: frontend/src/App.jsx (update)
```

**What to update:**
- Add `useState` + `useEffect` for health data in App
- Pass `services` prop to Layout (which passes to StatusBar)
- Pass `healthData`, `isLoading`, `error` to HealthPage

**React concept — Prop drilling:**
Data flows from parent → child → grandchild via props. When this gets deep (3+ levels), we'll use Context. But understanding prop drilling first is essential.

#### Step 2.8: Configure Vite Proxy for Development

```
File: frontend/vite.config.js (update)
```

**What to add:**
```js
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 3000,
    proxy: {
      "/api": {
        target: "http://localhost:8585",
        changeOrigin: true,
      },
    },
  },
});
```

**Why a proxy?**
- In development, React runs on port 3000, backend on 8585
- Browser blocks cross-origin requests (CORS)
- Vite proxy forwards `/api/*` requests to the backend — no CORS issues
- In production, Nginx does the same thing

With the proxy, `apiGet("/api/v1/health")` works without the full URL. Update `client.js` to use relative URLs when proxied.

### Week 2 Output

At the end of Week 2, you have:
- API client layer (`client.js`, `health.js`)
- Live health dashboard showing real backend service statuses
- Live status bar with colored indicators
- Working Vite proxy to backend
- Understanding of `useState`, `useEffect`, conditional rendering

---

## 6. Week 3 — Search Interface

> **Goal**: Build the search page with a search bar, filters, and results list. Learn controlled components, forms, event handling, and rendering lists.
>
> **Backend dependency**: Backend Weeks 3-4 (search and hybrid-search endpoints)

### React Concepts Introduced This Week

| Concept | What It Is | Why You Need It |
|---------|-----------|-----------------|
| **Controlled components** | Form inputs whose value is controlled by React state: `<input value={query} onChange={e => setQuery(e.target.value)} />`. React is the "single source of truth." | Search bar, filter inputs |
| **Event handling** | Functions that respond to user actions: `onChange`, `onSubmit`, `onClick`. Receive a synthetic event object `e`. | Form submission, filter changes |
| **Lifting state up** | When SearchBar and SearchResults both need the query, put the state in their common parent (SearchPage). | Coordinate search input → results |
| **useCallback** | `useCallback(fn, [deps])` — memoizes a function so it doesn't get recreated every render. Use when passing functions as props to child components. | Prevent unnecessary re-renders |
| **Debouncing** | Delay executing a function until the user stops typing for N milliseconds. Prevents firing an API call on every keystroke. | Efficient search-as-you-type (optional) |

### Step-by-Step Coding Order

#### Step 3.1: `src/api/search.js` — Search API Functions

```
File: frontend/src/api/search.js
```

**What to implement:**
- `async function searchPapers(params)` — calls `apiPost("/api/v1/search", params)`
  - `params`: `{ query, size, from_, fields_of_study, min_citations, year_range }`
- `async function hybridSearchPapers(params)` — calls `apiPost("/api/v1/hybrid-search", params)`
  - Same params + `{ use_hybrid: true }`

#### Step 3.2: `src/components/search/SearchBar.jsx` — Search Input

```
File: frontend/src/components/search/SearchBar.jsx
```

**What to implement:**
- A form with a text input and submit button
- Accept props: `query` (string), `onQueryChange` (function), `onSearch` (function), `isLoading` (boolean)
- Prevent form submission default (`e.preventDefault()`)
- Disable submit button while loading
- Tailwind: styled input with search icon, rounded corners

**React concept — Controlled components:**
```jsx
function SearchBar({ query, onQueryChange, onSearch, isLoading }) {
  function handleSubmit(e) {
    e.preventDefault(); // Don't reload the page!
    onSearch();
  }

  return (
    <form onSubmit={handleSubmit}>
      <input
        type="text"
        value={query}           // Value comes FROM React state
        onChange={(e) => onQueryChange(e.target.value)}  // Updates React state
        placeholder="Search papers..."
      />
      <button type="submit" disabled={isLoading}>
        Search
      </button>
    </form>
  );
}
```

The input's value is **always** equal to the `query` prop. Typing updates state via `onQueryChange`, which causes a re-render, which updates the input. This is "controlled" because React controls the value.

#### Step 3.3: `src/components/search/FilterPanel.jsx` — Search Filters

```
File: frontend/src/components/search/FilterPanel.jsx
```

**What to implement:**
- Accept props: `filters` (object), `onFilterChange` (function)
- Filter controls:
  - `size` — dropdown (10, 20, 50 results per page)
  - `fields_of_study` — multi-select or checkboxes (CS, Math, Biology, Physics, etc.)
  - `min_citations` — number input
  - `year_range` — two number inputs (from/to year)
  - `use_hybrid` — toggle switch (checkbox styled as toggle)
- Each input calls `onFilterChange(filterName, value)` when changed

**React concept — Handling multiple form inputs:**
```jsx
function FilterPanel({ filters, onFilterChange }) {
  return (
    <div>
      <label>Results per page</label>
      <select
        value={filters.size}
        onChange={(e) => onFilterChange("size", Number(e.target.value))}
      >
        <option value={10}>10</option>
        <option value={20}>20</option>
        <option value={50}>50</option>
      </select>

      <label>
        <input
          type="checkbox"
          checked={filters.use_hybrid}
          onChange={(e) => onFilterChange("use_hybrid", e.target.checked)}
        />
        Hybrid Search (BM25 + Semantic)
      </label>
    </div>
  );
}
```

Notice: checkboxes use `checked` and `e.target.checked`, not `value` and `e.target.value`.

#### Step 3.4: `src/components/search/PaperCard.jsx` — Single Paper Result

```
File: frontend/src/components/search/PaperCard.jsx
```

**What to implement:**
- Accept props: `paper` (object with title, authors, abstract, year, venue, citationCount, fieldsOfStudy, score)
- Display:
  - Title (clickable → links to Semantic Scholar page)
  - Authors (first 3, then "+ N more")
  - Year and venue
  - Abstract (truncated to ~200 chars with "Show more" toggle)
  - Citation count badge
  - Fields of study as badges
  - Relevance score (if available)
- Tailwind: white card with shadow, hover effect

**React concept — Local state for UI-only concerns:**
```jsx
function PaperCard({ paper }) {
  // This state is local — only this card cares about it
  const [showFullAbstract, setShowFullAbstract] = useState(false);

  const displayAbstract = showFullAbstract
    ? paper.abstract
    : paper.abstract?.slice(0, 200) + "...";

  return (
    <div className="bg-white rounded-lg shadow p-4 hover:shadow-md transition">
      <h3>{paper.title}</h3>
      <p>{displayAbstract}</p>
      {paper.abstract?.length > 200 && (
        <button onClick={() => setShowFullAbstract(!showFullAbstract)}>
          {showFullAbstract ? "Show less" : "Show more"}
        </button>
      )}
    </div>
  );
}
```

#### Step 3.5: `src/components/search/SearchResults.jsx` — Results List

```
File: frontend/src/components/search/SearchResults.jsx
```

**What to implement:**
- Accept props: `results` (object with `hits`, `total`, `query`, `search_mode`), `isLoading`, `error`
- Header: "X results for 'query'" + search mode badge (BM25 / Hybrid)
- Map over `results.hits` and render `PaperCard` for each
- Empty state: "No papers found. Try different search terms."
- Loading state: show LoadingSpinner
- Error state: show ErrorMessage

#### Step 3.6: `src/components/search/Pagination.jsx` — Page Navigation

```
File: frontend/src/components/search/Pagination.jsx
```

**What to implement:**
- Accept props: `total` (number), `currentPage` (number), `pageSize` (number), `onPageChange` (function)
- Calculate total pages: `Math.ceil(total / pageSize)`
- Show "Previous" / "Next" buttons + current page indicator
- Disable Previous on page 1, Next on last page

#### Step 3.7: `src/pages/SearchPage.jsx` — Search Page (Orchestrator)

```
File: frontend/src/pages/SearchPage.jsx
```

**What to implement:**
- This is the **orchestrator** component — it holds all state and coordinates child components
- State:
  - `query` (string)
  - `filters` (object: size, fields_of_study, min_citations, year_range, use_hybrid)
  - `results` (object or null)
  - `isLoading` (boolean)
  - `error` (string or null)
  - `currentPage` (number, starting at 1)
- Functions:
  - `handleSearch()` — calls the appropriate API (search or hybrid-search) based on `filters.use_hybrid`
  - `handleQueryChange(value)` — updates query state
  - `handleFilterChange(name, value)` — updates filter state
  - `handlePageChange(page)` — updates page, recalculates `from_`, triggers search
- Render:
  - `<SearchBar>` with query state + handlers
  - `<SearchResults>` with results + loading/error states
  - `<Pagination>` below results

**React concept — The "smart/presentational" pattern:**
- `SearchPage` is the **smart** (container) component — it manages state and logic
- `SearchBar`, `PaperCard`, etc. are **presentational** — they receive data via props and render UI
- This separation makes components reusable and testable

#### Step 3.8: `src/App.jsx` — Add Page Switching (Temporary)

```
File: frontend/src/App.jsx (update)
```

Since we don't have React Router yet:
- Add a simple state-based page switcher: `const [currentPage, setCurrentPage] = useState("home")`
- Use the Navbar links to change `currentPage`
- Conditionally render `<HomePage>`, `<SearchPage>`, or `<HealthPage>` based on `currentPage`

This is temporary — Week 5 replaces it with proper routing.

#### Step 3.9: Inject Filters into Sidebar

```
File: Update Layout or SearchPage
```

**What to do:**
- When on the search page, render `<FilterPanel>` inside the sidebar area
- Pass it as `sidebarContent` prop to Layout

### Week 3 Output

At the end of Week 3, you have:
- Full search interface with query input, filters, and results
- Paper cards with title, authors, abstract, citations, fields of study
- Hybrid search toggle (BM25 vs BM25 + semantic)
- Pagination
- Filter panel in the sidebar
- Understanding of controlled forms, event handling, lifting state

---

## 7. Week 4 — Chat Interface & Streaming

> **Goal**: Build the chat interface with streaming responses via Server-Sent Events (SSE). Learn `useRef`, `useReducer`, custom hooks, and working with streaming data.
>
> **Backend dependency**: Backend Week 5 (ask and stream endpoints)

### React Concepts Introduced This Week

| Concept | What It Is | Why You Need It |
|---------|-----------|-----------------|
| **useRef** | `const ref = useRef(initialValue)` — a "box" that holds a mutable value that persists across renders WITHOUT causing re-renders. Also used to reference DOM elements. | Auto-scroll chat to bottom, hold EventSource instance |
| **useReducer** | `const [state, dispatch] = useReducer(reducer, initialState)` — like `useState` but for complex state with multiple sub-values. Uses a reducer function (like Redux, but local). | Chat message history (add, update, clear) |
| **Custom hooks** | Functions starting with `use` that compose built-in hooks. Encapsulate reusable stateful logic. | `useChat()`, `useStreaming()` |
| **EventSource / SSE** | Browser API for receiving server-sent events. The server pushes data to the client over a long-lived HTTP connection. | Streaming LLM token responses |
| **Cleanup functions** | `useEffect(() => { ... return () => cleanup(); }, [])` — the returned function runs when the component unmounts or before the effect re-runs. | Close EventSource connections |

### Step-by-Step Coding Order

#### Step 4.1: `src/api/chat.js` — Chat API Functions

```
File: frontend/src/api/chat.js
```

**What to implement:**
- `async function askQuestion(params)` — calls `apiPost("/api/v1/ask", params)` for non-streaming
  - `params`: `{ query, top_k, use_hybrid, model, fields_of_study }`
  - Returns: `{ query, answer, sources, chunks_used, execution_time }`
- `function streamQuestion(params, callbacks)` — SSE streaming version
  - Creates a POST request to `/api/v1/stream`
  - Accepts callback functions: `onToken(token)`, `onSource(source)`, `onComplete(fullResponse)`, `onError(error)`
  - Returns a cleanup function to abort the stream

**React concept — SSE with fetch (not EventSource):**

`EventSource` only supports GET requests. Since the backend uses POST for `/stream`, we use `fetch` with a readable stream:

```js
export function streamQuestion(params, { onToken, onSource, onComplete, onError }) {
  const controller = new AbortController();

  async function startStream() {
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/stream`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(params),
        signal: controller.signal,
      });

      const reader = response.body.getReader();
      const decoder = new TextDecoder();

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value, { stream: true });
        // Parse SSE format: "data: {...}\n\n"
        const lines = chunk.split("\n");
        for (const line of lines) {
          if (line.startsWith("data: ")) {
            const data = JSON.parse(line.slice(6));
            if (data.type === "token") onToken(data.content);
            else if (data.type === "source") onSource(data.content);
            else if (data.type === "complete") onComplete(data.content);
          }
        }
      }
    } catch (err) {
      if (err.name !== "AbortError") onError(err.message);
    }
  }

  startStream();

  // Return cleanup function
  return () => controller.abort();
}
```

#### Step 4.2: `src/hooks/useChat.js` — Chat State Management Hook

```
File: frontend/src/hooks/useChat.js
```

**What to implement:**
- A custom hook that manages the entire chat state
- Uses `useReducer` for message history
- State shape:
  ```js
  {
    messages: [{ id, role: "user"|"assistant", content, sources, timestamp }],
    isStreaming: boolean,
    error: string | null
  }
  ```
- Actions:
  - `ADD_USER_MESSAGE` — append a user message
  - `ADD_ASSISTANT_MESSAGE` — append an empty assistant message (placeholder for streaming)
  - `APPEND_TOKEN` — append a token to the last assistant message's content
  - `ADD_SOURCE` — add a source to the last assistant message
  - `COMPLETE_STREAM` — mark streaming as done
  - `SET_ERROR` — set error state
  - `CLEAR_MESSAGES` — clear all messages
- Returns: `{ messages, isStreaming, error, sendMessage, clearMessages }`

**React concept — useReducer for complex state:**
```js
function chatReducer(state, action) {
  switch (action.type) {
    case "ADD_USER_MESSAGE":
      return {
        ...state,
        messages: [...state.messages, {
          id: Date.now(),
          role: "user",
          content: action.payload,
          timestamp: new Date(),
        }],
      };
    case "APPEND_TOKEN":
      return {
        ...state,
        messages: state.messages.map((msg, i) =>
          i === state.messages.length - 1
            ? { ...msg, content: msg.content + action.payload }
            : msg
        ),
      };
    // ... other cases
    default:
      return state;
  }
}

export function useChat() {
  const [state, dispatch] = useReducer(chatReducer, {
    messages: [],
    isStreaming: false,
    error: null,
  });

  // ... sendMessage function that dispatches actions
  return { ...state, sendMessage, clearMessages };
}
```

**Why useReducer instead of useState?**
- Chat state has many interrelated pieces (messages, streaming flag, errors)
- Multiple actions update state in predictable patterns
- Reducer makes state transitions explicit and debuggable
- Easier to test the reducer function in isolation

#### Step 4.3: `src/components/chat/ChatMessage.jsx` — Single Message

```
File: frontend/src/components/chat/ChatMessage.jsx
```

**What to implement:**
- Accept props: `message` (object with role, content, sources, timestamp)
- User messages: right-aligned, blue background
- Assistant messages: left-aligned, gray background
- Format timestamp
- If `sources` array is not empty, render source citations below the message
- For assistant messages mid-stream, show a blinking cursor at the end

#### Step 4.4: `src/components/chat/SourceCard.jsx` — Source Citation

```
File: frontend/src/components/chat/SourceCard.jsx
```

**What to implement:**
- Accept props: `source` (object with title, paper_id, year, venue, relevance_score, chunk_preview)
- Compact card showing paper title (linked to Semantic Scholar), year, venue
- Small text preview of the chunk that was used
- Relevance score badge
- Link: `https://www.semanticscholar.org/paper/${paper_id}`

#### Step 4.5: `src/components/chat/ChatInput.jsx` — Message Input

```
File: frontend/src/components/chat/ChatInput.jsx
```

**What to implement:**
- Textarea (not input) for multi-line queries
- Accept props: `onSend` (function), `disabled` (boolean — true while streaming)
- Submit on Enter (but Shift+Enter for newline)
- Send button with icon
- Clear input after sending

**React concept — Handling keyboard events:**
```jsx
function handleKeyDown(e) {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    handleSend();
  }
}
```

#### Step 4.6: `src/components/chat/ChatPanel.jsx` — Chat Container

```
File: frontend/src/components/chat/ChatPanel.jsx
```

**What to implement:**
- Accept props from `useChat()`: `messages`, `isStreaming`, `error`, `sendMessage`, `clearMessages`
- Render list of `ChatMessage` components
- Auto-scroll to bottom when new messages arrive
- Show "Clear chat" button in header

**React concept — useRef for DOM manipulation (auto-scroll):**
```jsx
function ChatPanel({ messages, isStreaming, sendMessage }) {
  const messagesEndRef = useRef(null);

  // Scroll to bottom whenever messages change
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  return (
    <div className="flex flex-col h-full">
      <div className="flex-1 overflow-auto p-4">
        {messages.map((msg) => (
          <ChatMessage key={msg.id} message={msg} />
        ))}
        {/* Invisible element at the bottom — we scroll to this */}
        <div ref={messagesEndRef} />
      </div>
      <ChatInput onSend={sendMessage} disabled={isStreaming} />
    </div>
  );
}
```

**How `ref` works here:**
- `useRef(null)` creates a ref object: `{ current: null }`
- `<div ref={messagesEndRef} />` — React sets `messagesEndRef.current` to this DOM element
- `messagesEndRef.current.scrollIntoView()` — standard DOM API to scroll it into view
- Unlike state, changing `ref.current` does NOT cause a re-render

#### Step 4.7: `src/pages/ChatPage.jsx` — Chat Page

```
File: frontend/src/pages/ChatPage.jsx
```

**What to implement:**
- Use the `useChat()` hook to get state + actions
- Render `ChatPanel` with the hook's return values
- Add a small settings section in the sidebar: model selector, top_k slider, hybrid toggle
  - These are local state for now (not yet in Context)

#### Step 4.8: `src/App.jsx` — Add Chat to Page Switcher

```
File: frontend/src/App.jsx (update)
```

Add `ChatPage` to the temporary page switcher. Make it the default view since this is a "chat-first" app.

### Week 4 Output

At the end of Week 4, you have:
- Full chat interface with user/assistant messages
- Streaming token display via SSE
- Source citations with Semantic Scholar links
- Auto-scrolling message list
- Chat history in memory
- Custom `useChat` hook with useReducer
- Understanding of useRef, useReducer, custom hooks, and streaming

---

## 8. Week 5 — Routing, Agent Mode & Synthesis

> **Goal**: Add proper client-side routing with React Router. Build agent mode (reasoning trace display) and the synthesis page. Introduce React Context for global settings.
>
> **Backend dependency**: Backend Weeks 7-8 (ask-agent, synthesize, and memory endpoints)

### React Concepts Introduced This Week

| Concept | What It Is | Why You Need It |
|---------|-----------|-----------------|
| **React Router** | Library for client-side routing. Maps URL paths to components. No page reloads. | Navigate between Chat, Search, Synthesis, Health |
| **`<Link>`** | Router component that navigates without reloading: `<Link to="/search">Search</Link>` | Replace `<a href>` tags in Navbar |
| **`useNavigate`** | Hook to navigate programmatically: `const navigate = useNavigate(); navigate("/chat")` | Redirect after actions |
| **`<Outlet>`** | Renders the child route's component inside a layout. Like `{children}` but for routes. | Layout wraps all pages |
| **React Context** | Share data across components without prop drilling. `createContext()` + `Provider` + `useContext()` | Global settings (theme, model, filters) |
| **`useContext`** | `const settings = useContext(SettingsContext)` — consumes Context values | Access global settings in any component |

### Step-by-Step Coding Order

#### Step 5.1: Install React Router

```bash
cd frontend
npm install react-router
```

#### Step 5.2: `src/context/SettingsContext.jsx` — Global Settings

```
File: frontend/src/context/SettingsContext.jsx
```

**What to implement:**
- Create a Context for app-wide settings
- Settings shape:
  ```js
  {
    model: "llama3.2:1b",       // LLM model name
    topK: 5,                     // Number of search results for RAG
    useHybrid: true,             // BM25 + semantic
    useAgent: false,             // Agent mode vs regular chat
    theme: "light",              // "light" | "dark" — for Week 6
  }
  ```
- `SettingsProvider` component wraps the app and provides `{ settings, updateSetting }`
- Persist settings to localStorage so they survive page refresh

**React concept — Context in 3 steps:**

```jsx
import { createContext, useContext, useState } from "react";

// Step 1: Create the Context
const SettingsContext = createContext(null);

// Step 2: Create a Provider component
export function SettingsProvider({ children }) {
  const [settings, setSettings] = useState({
    model: "llama3.2:1b",
    topK: 5,
    useHybrid: true,
    useAgent: false,
    theme: "light",
  });

  function updateSetting(key, value) {
    setSettings((prev) => ({ ...prev, [key]: value }));
  }

  return (
    <SettingsContext.Provider value={{ settings, updateSetting }}>
      {children}
    </SettingsContext.Provider>
  );
}

// Step 3: Custom hook to consume it (cleaner than useContext everywhere)
export function useSettings() {
  const context = useContext(SettingsContext);
  if (!context) throw new Error("useSettings must be used within SettingsProvider");
  return context;
}
```

**When to use Context vs props:**
- **Props**: data needed by 1-2 levels deep, or varies by instance
- **Context**: data needed by many components at different levels (theme, auth, settings)

#### Step 5.3: `src/hooks/useLocalStorage.js` — Persist to localStorage

```
File: frontend/src/hooks/useLocalStorage.js
```

**What to implement:**
- Custom hook: `useLocalStorage(key, defaultValue)`
- Like `useState`, but reads initial value from localStorage and writes changes back
- Returns `[storedValue, setStoredValue]`

```js
export function useLocalStorage(key, defaultValue) {
  const [storedValue, setStoredValue] = useState(() => {
    try {
      const item = window.localStorage.getItem(key);
      return item ? JSON.parse(item) : defaultValue;
    } catch {
      return defaultValue;
    }
  });

  function setValue(value) {
    setStoredValue(value);
    window.localStorage.setItem(key, JSON.stringify(value));
  }

  return [storedValue, setValue];
}
```

Use this in `SettingsProvider` to persist settings.

#### Step 5.4: `src/App.jsx` — Add React Router

```
File: frontend/src/App.jsx (rewrite)
```

**What to implement:**
- Wrap app in `SettingsProvider`
- Define routes using `createBrowserRouter` and `RouterProvider`
- Layout as the root route with `<Outlet />` for child routes
- Routes:
  - `/` → ChatPage (default — chat-first)
  - `/search` → SearchPage
  - `/synthesis` → SynthesisPage
  - `/health` → HealthPage
  - `*` → NotFoundPage

```jsx
import { createBrowserRouter, RouterProvider } from "react-router";
import { SettingsProvider } from "./context/SettingsContext";
import Layout from "./components/layout/Layout";
import ChatPage from "./pages/ChatPage";
import SearchPage from "./pages/SearchPage";
import SynthesisPage from "./pages/SynthesisPage";
import HealthPage from "./pages/HealthPage";
import NotFoundPage from "./pages/NotFoundPage";

const router = createBrowserRouter([
  {
    path: "/",
    element: <Layout />,
    children: [
      { index: true, element: <ChatPage /> },
      { path: "search", element: <SearchPage /> },
      { path: "synthesis", element: <SynthesisPage /> },
      { path: "health", element: <HealthPage /> },
      { path: "*", element: <NotFoundPage /> },
    ],
  },
]);

function App() {
  return (
    <SettingsProvider>
      <RouterProvider router={router} />
    </SettingsProvider>
  );
}
```

#### Step 5.5: Update Layout to Use Outlet

```
File: frontend/src/components/layout/Layout.jsx (update)
```

**What to change:**
- Replace `{children}` with `<Outlet />` from React Router
- This renders whichever child route matches the current URL

```jsx
import { Outlet } from "react-router";

function Layout() {
  return (
    <div className="flex flex-col h-screen">
      <Navbar />
      <div className="flex flex-1 overflow-hidden">
        <Sidebar />
        <main className="flex-1 overflow-auto p-6">
          <Outlet />  {/* ← Router renders the matching page here */}
        </main>
      </div>
      <StatusBar />
    </div>
  );
}
```

#### Step 5.6: Update Navbar to Use `<Link>`

```
File: frontend/src/components/layout/Navbar.jsx (update)
```

**What to change:**
- Replace `<a href>` tags with `<Link to>` from React Router
- Use `useLocation()` hook to highlight the active link

```jsx
import { Link, useLocation } from "react-router";

function Navbar() {
  const location = useLocation();

  return (
    <nav>
      {NAV_LINKS.map((link) => (
        <Link
          key={link.path}
          to={link.path}
          className={location.pathname === link.path ? "text-white font-bold" : "text-gray-400"}
        >
          {link.icon} {link.label}
        </Link>
      ))}
    </nav>
  );
}
```

#### Step 5.7: `src/api/agent.js` — Agent API

```
File: frontend/src/api/agent.js
```

**What to implement:**
- `async function askAgent(params)` — calls `apiPost("/api/v1/ask-agent", params)`
- Same params as `/ask`, returns same shape + `reasoning_trace`

#### Step 5.8: `src/components/agent/ReasoningTrace.jsx` — Trace Visualization

```
File: frontend/src/components/agent/ReasoningTrace.jsx
```

**What to implement:**
- Accept props: `trace` (array of steps from LangGraph)
- Each step has: `node` (name), `action` (what it did), `result` (outcome), `duration_ms`
- Render as a vertical timeline / step list:
  ```
  ● Guardrail → ✅ Scientific research question detected
  ● Retrieve → Found 5 relevant chunks
  ● Grade → 4/5 chunks relevant, removing 1
  ● Generate → Answer generated (1.2s)
  ```
- Each step has an expand/collapse for full details
- Color-code: green for success, yellow for retry, red for failure

#### Step 5.9: Update `src/pages/ChatPage.jsx` — Add Agent Mode

```
File: frontend/src/pages/ChatPage.jsx (update)
```

**What to update:**
- Read `useAgent` from SettingsContext
- If `useAgent` is true, call `/ask-agent` instead of `/ask` or `/stream`
- Show `ReasoningTrace` component below agent responses
- Add toggle in the page header to switch between regular and agent mode

#### Step 5.10: `src/api/synthesis.js` — Synthesis API

```
File: frontend/src/api/synthesis.js
```

**What to implement:**
- `async function synthesizePapers(params)` — calls `apiPost("/api/v1/synthesize", params)`
  - `params`: `{ queries: string[], use_agent: boolean }`
  - Returns: `{ synthesis, papers_included, contradictions, key_findings }`

#### Step 5.11: `src/api/memory.js` — Memory API

```
File: frontend/src/api/memory.js
```

**What to implement:**
- `async function fetchMemories(query)` — calls `apiGet("/api/v1/memory?query=...")`
- Returns array of memory items

#### Step 5.12: `src/components/synthesis/SynthesisForm.jsx` — Multi-Query Input

```
File: frontend/src/components/synthesis/SynthesisForm.jsx
```

**What to implement:**
- Accept props: `onSubmit` (function), `isLoading` (boolean)
- Dynamic list of query inputs — user can add/remove research questions
- "Add another question" button
- "Synthesize" submit button
- Each query has a text input and a remove (×) button

**React concept — Dynamic list management:**
```jsx
const [queries, setQueries] = useState([""]);

function addQuery() {
  setQueries([...queries, ""]);
}

function removeQuery(index) {
  setQueries(queries.filter((_, i) => i !== index));
}

function updateQuery(index, value) {
  setQueries(queries.map((q, i) => (i === index ? value : q)));
}
```

#### Step 5.13: `src/components/synthesis/ContradictionCard.jsx` — Contradiction Display

```
File: frontend/src/components/synthesis/ContradictionCard.jsx
```

**What to implement:**
- Accept props: `contradiction` (object with paper_a, paper_b, finding_a, finding_b, explanation)
- Two-column layout: Paper A's finding vs Paper B's finding
- Red highlight bar between them indicating conflict
- Explanation text below

#### Step 5.14: `src/components/synthesis/FindingsList.jsx` — Key Findings

```
File: frontend/src/components/synthesis/FindingsList.jsx
```

**What to implement:**
- Accept props: `findings` (array of { finding, supporting_papers, confidence })
- List of findings with supporting paper citations
- Confidence indicator (high/medium/low with color)

#### Step 5.15: `src/pages/SynthesisPage.jsx` — Synthesis Orchestrator

```
File: frontend/src/pages/SynthesisPage.jsx
```

**What to implement:**
- State: `queries`, `synthesisResult`, `isLoading`, `error`
- Render `SynthesisForm`, and when submitted:
  - Call `synthesizePapers()`
  - Show results: synthesis text, `FindingsList`, `ContradictionCard` list

#### Step 5.16: `src/components/memory/MemoryCard.jsx` — Memory Item

```
File: frontend/src/components/memory/MemoryCard.jsx
```

**What to implement:**
- Accept props: `memory` (object with query, summary, timestamp, relevance_score)
- Compact card showing the original query, summary, and when it was stored
- Click to expand full details

#### Step 5.17: `src/components/memory/MemorySidebar.jsx` — Memory Panel

```
File: frontend/src/components/memory/MemorySidebar.jsx
```

**What to implement:**
- Fetches memories related to the current query (uses the chat context)
- Shows a list of `MemoryCard` components in the sidebar
- "Related Research" header
- Empty state when no memories found

#### Step 5.18: `src/pages/NotFoundPage.jsx` — 404 Page

```
File: frontend/src/pages/NotFoundPage.jsx
```

Simple 404 page with a link back to the home page.

### Week 5 Output

At the end of Week 5, you have:
- Full client-side routing (Chat, Search, Synthesis, Health, 404)
- Agent mode with reasoning trace visualization
- Synthesis page with multi-query form, findings, and contradiction cards
- Research memory sidebar
- Global settings via React Context
- Settings persisted to localStorage
- All major features connected to backend API endpoints

---

## 9. Week 6 — Production Polish & Deployment

> **Goal**: Error handling, dark/light theme, responsive design, testing, Docker + Nginx deployment, and compose.yml integration.
>
> **Backend dependency**: All backend services should be running

### React Concepts Introduced This Week

| Concept | What It Is | Why You Need It |
|---------|-----------|-----------------|
| **Error Boundaries** | Class component that catches JavaScript errors in its child component tree. Prevents the whole app from crashing. | Graceful error handling |
| **React.lazy + Suspense** | `lazy(() => import("./Page"))` — loads component code only when needed. `<Suspense>` shows fallback while loading. | Faster initial page load |
| **React Testing Library** | Test components by simulating how users interact with them (click, type, see text) rather than testing implementation details. | Verify components work correctly |
| **Vitest** | Vite-native test runner. Same config as Vite, fast, ESM-native. | Run tests |

### Step-by-Step Coding Order

#### Step 6.1: `src/components/common/ErrorBoundary.jsx` — Catch Errors

```
File: frontend/src/components/common/ErrorBoundary.jsx
```

**What to implement:**
- A class component (this is one of the few cases where class components are still needed — Error Boundaries don't have a hooks equivalent yet)
- Catches errors in child components via `componentDidCatch`
- Shows a fallback UI with error details and a "Reload" button
- Logs errors (console.error for now)

```jsx
import { Component } from "react";

class ErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, error };
  }

  componentDidCatch(error, errorInfo) {
    console.error("ErrorBoundary caught:", error, errorInfo);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="flex flex-col items-center justify-center h-full">
          <h2>Something went wrong</h2>
          <p>{this.state.error?.message}</p>
          <button onClick={() => window.location.reload()}>Reload</button>
        </div>
      );
    }
    return this.props.children;
  }
}

export default ErrorBoundary;
```

Wrap it around the Router in `App.jsx`.

#### Step 6.2: Dark/Light Theme Toggle

```
File: Update SettingsContext + Layout + index.css
```

**What to implement:**
- The `theme` setting in SettingsContext already exists
- Add a toggle button in the Navbar
- Tailwind v4 supports dark mode via the `dark:` variant
- Apply the `dark` class to the `<html>` element based on theme setting:
  ```jsx
  useEffect(() => {
    document.documentElement.classList.toggle("dark", settings.theme === "dark");
  }, [settings.theme]);
  ```
- Update components to use `dark:` variants for colors:
  - `bg-white dark:bg-gray-800`
  - `text-gray-900 dark:text-gray-100`

#### Step 6.3: Responsive Design

```
File: Update Layout, Sidebar, Navbar
```

**What to implement:**
- Sidebar collapses to a hamburger menu on mobile (`md:` breakpoint)
- Navbar stacks vertically on small screens
- Chat input remains fixed at the bottom on mobile
- Paper cards stack vertically on small screens, grid on desktop

**Tailwind responsive prefixes:**
```jsx
// Default = mobile, md: = tablet+, lg: = desktop+
<div className="flex flex-col md:flex-row">
  <aside className="hidden md:block w-60">...</aside>
  <main className="flex-1">...</main>
</div>
```

#### Step 6.4: Lazy Loading Pages

```
File: frontend/src/App.jsx (update)
```

**What to update:**
- Use `React.lazy()` for page components
- Wrap routes in `<Suspense>` with a LoadingSpinner fallback

```jsx
import { lazy, Suspense } from "react";

const ChatPage = lazy(() => import("./pages/ChatPage"));
const SearchPage = lazy(() => import("./pages/SearchPage"));
const SynthesisPage = lazy(() => import("./pages/SynthesisPage"));
const HealthPage = lazy(() => import("./pages/HealthPage"));

// In the router config:
{ index: true, element: <Suspense fallback={<LoadingSpinner />}><ChatPage /></Suspense> }
```

This splits the JavaScript bundle — users only download code for the page they visit.

#### Step 6.5: Testing Setup

```bash
cd frontend
npm install --save-dev vitest @testing-library/react @testing-library/jest-dom @testing-library/user-event jsdom
```

**Configure Vitest** — add to `vite.config.js`:
```js
export default defineConfig({
  // ... existing config
  test: {
    globals: true,
    environment: "jsdom",
    setupFiles: "./tests/setup.js",
  },
});
```

**Create test setup** — `tests/setup.js`:
```js
import "@testing-library/jest-dom";
```

**Add test script** to `package.json`:
```json
{
  "scripts": {
    "test": "vitest",
    "test:run": "vitest run"
  }
}
```

#### Step 6.6: Write Tests

```
File: frontend/tests/components/LoadingSpinner.test.jsx
File: frontend/tests/components/Badge.test.jsx
File: frontend/tests/components/PaperCard.test.jsx
File: frontend/tests/components/SearchBar.test.jsx
File: frontend/tests/hooks/useLocalStorage.test.js
```

**Example test — testing PaperCard renders correctly:**
```jsx
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import PaperCard from "../../src/components/search/PaperCard";

test("renders paper title and authors", () => {
  const paper = {
    title: "Attention Is All You Need",
    authors: [{ name: "Vaswani" }, { name: "Shazeer" }],
    year: 2017,
    abstract: "We propose a new architecture...",
    citation_count: 100000,
  };

  render(<PaperCard paper={paper} />);

  expect(screen.getByText("Attention Is All You Need")).toBeInTheDocument();
  expect(screen.getByText(/Vaswani/)).toBeInTheDocument();
  expect(screen.getByText("2017")).toBeInTheDocument();
});

test("truncates long abstracts", async () => {
  const paper = {
    title: "Test",
    authors: [],
    abstract: "A".repeat(300),
  };

  render(<PaperCard paper={paper} />);
  expect(screen.getByText(/Show more/)).toBeInTheDocument();

  await userEvent.click(screen.getByText("Show more"));
  expect(screen.getByText(/Show less/)).toBeInTheDocument();
});
```

**React Testing Library philosophy:**
- Test what the **user sees and does**, not implementation details
- Use `screen.getByText()`, `screen.getByRole()` — find elements like a user would
- Use `userEvent.click()`, `userEvent.type()` — simulate real user actions
- NEVER test state variables directly — test the rendered output

#### Step 6.7: `frontend/Dockerfile` — Production Build

```
File: frontend/Dockerfile
```

**What to implement:**
- Multi-stage build:
  1. **Build stage**: Node 22 Alpine, `npm ci`, `npm run build` → produces `dist/`
  2. **Production stage**: Nginx Alpine, copy `dist/` + custom `nginx.conf`

```dockerfile
# Stage 1: Build
FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

# Stage 2: Serve
FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

#### Step 6.8: `frontend/nginx.conf` — Reverse Proxy + SPA Routing

```
File: frontend/nginx.conf
```

**What to implement:**
```nginx
server {
    listen 80;
    root /usr/share/nginx/html;
    index index.html;

    # SPA fallback — all routes serve index.html (React Router handles routing)
    location / {
        try_files $uri $uri/ /index.html;
    }

    # Proxy API requests to the FastAPI backend
    location /api/ {
        proxy_pass http://api:8585;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;

        # SSE streaming support
        proxy_buffering off;
        proxy_cache off;
        proxy_read_timeout 300s;
    }
}
```

**Key points:**
- `try_files $uri $uri/ /index.html` — essential for client-side routing. Without it, refreshing `/search` returns a 404 because Nginx looks for a file called `search`.
- `/api/` proxy to `http://api:8585` — Docker service name resolution. The `api` service in compose.yml is reachable by hostname.
- `proxy_buffering off` — required for SSE streaming to work

#### Step 6.9: Update `compose.yml` — Add Frontend Service

```
File: PaperLens/compose.yml (update)
```

**What to add:**
```yaml
  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    ports:
      - "3000:80"
    depends_on:
      api:
        condition: service_healthy
    networks:
      - paperlens-network
```

**Port mapping:** `3000:80` — access the frontend at `http://localhost:3000` in production Docker mode.

#### Step 6.10: `frontend/.dockerignore` — Exclude Unnecessary Files

```
File: frontend/.dockerignore
```

```
node_modules
dist
.env
.env.local
*.md
tests
```

### Week 6 Output

At the end of Week 6, you have:
- Error boundaries preventing full-app crashes
- Dark/light theme toggle with Tailwind dark mode
- Responsive layout (mobile hamburger menu, stacked cards)
- Lazy-loaded pages for faster initial load
- Test suite with Vitest + React Testing Library
- Production Docker build with Nginx
- Frontend service in compose.yml (accessible at localhost:3000)
- API requests proxied to FastAPI backend
- SSE streaming working through Nginx

---

## 10. Testing Strategy

### Test Pyramid

```
        ╱╲
       ╱  ╲
      ╱ E2E ╲        (0 — out of scope for now)
     ╱────────╲
    ╱Integration╲     (5-10 tests: API client + mock server)
   ╱──────────────╲
  ╱   Unit Tests    ╲  (20-30 tests: components + hooks)
 ╱────────────────────╲
```

### What to Test

| Category | What to Test | Tool |
|----------|-------------|------|
| **Components** | Renders correct text, responds to clicks, shows loading/error states | React Testing Library |
| **Custom hooks** | State changes, return values, side effects | `renderHook` from RTL |
| **API client** | Correct URL construction, error handling, response parsing | Vitest mocks |
| **Reducers** | State transitions for each action type | Plain Vitest (pure function) |
| **Utils** | Formatters, constants, helpers | Plain Vitest |

### What NOT to Test

- Implementation details (internal state, method calls)
- Styling / CSS classes
- Third-party libraries (React Router, Tailwind)
- Exact HTML structure

### Test File Naming

```
tests/
├── setup.js
├── components/
│   ├── LoadingSpinner.test.jsx
│   ├── Badge.test.jsx
│   ├── PaperCard.test.jsx
│   ├── SearchBar.test.jsx
│   ├── ChatMessage.test.jsx
│   ├── ChatInput.test.jsx
│   └── HealthDashboard.test.jsx
└── hooks/
    ├── useChat.test.js
    └── useLocalStorage.test.js
```

---

## 11. React Concepts Reference

A quick reference for every React concept used in this project, organized by when you'll encounter them.

### Week 1 Concepts

| Concept | Syntax | Description |
|---------|--------|-------------|
| JSX | `<div className="...">text</div>` | HTML-like syntax that compiles to JavaScript |
| Component | `function MyComponent() { return <div />; }` | Reusable UI building block |
| Props | `function Card({ title, children }) { ... }` | Read-only arguments passed to components |
| Children | `<Layout>{content}</Layout>` | Content between opening/closing tags |
| Fragments | `<>...</>` | Group elements without adding a DOM node |
| List rendering | `{items.map(item => <Item key={item.id} />)}` | Render arrays with `.map()`, require `key` |

### Week 2 Concepts

| Concept | Syntax | Description |
|---------|--------|-------------|
| useState | `const [val, setVal] = useState(init)` | Component-level state that triggers re-renders |
| useEffect | `useEffect(() => { ... }, [deps])` | Side effects (API calls, timers) after render |
| Conditional rendering | `{condition ? <A /> : <B />}` | Show different UI based on state |
| async/await in effects | `useEffect(() => { async function f() { await... } f(); }, [])` | Async operations inside effects |

### Week 3 Concepts

| Concept | Syntax | Description |
|---------|--------|-------------|
| Controlled inputs | `<input value={state} onChange={e => setState(e.target.value)} />` | React controls the input value |
| Event handling | `<button onClick={handleClick}>` | Respond to user interactions |
| Lifting state up | Move state to the nearest common parent | Share state between siblings |
| Form submission | `<form onSubmit={handleSubmit}>` with `e.preventDefault()` | Handle form data without page reload |

### Week 4 Concepts

| Concept | Syntax | Description |
|---------|--------|-------------|
| useRef | `const ref = useRef(null)` | Mutable value that persists without re-rendering |
| DOM refs | `<div ref={myRef} />` → `myRef.current` | Access DOM elements directly |
| useReducer | `const [state, dispatch] = useReducer(reducer, init)` | Complex state with action-based updates |
| Custom hooks | `function useChat() { ... return { messages, send }; }` | Reusable stateful logic |
| Cleanup | `useEffect(() => { ... return () => cleanup(); }, [])` | Run code when component unmounts |

### Week 5 Concepts

| Concept | Syntax | Description |
|---------|--------|-------------|
| React Router | `createBrowserRouter([{ path: "/", element: <Page /> }])` | Map URLs to components |
| `<Link>` | `<Link to="/search">Search</Link>` | Navigate without page reload |
| `<Outlet>` | Inside layout: renders matched child route | Nested routing |
| createContext | `const Ctx = createContext(null)` | Create a data channel |
| Provider | `<Ctx.Provider value={data}>{children}</Ctx.Provider>` | Supply data to descendants |
| useContext | `const data = useContext(Ctx)` | Consume shared data |

### Week 6 Concepts

| Concept | Syntax | Description |
|---------|--------|-------------|
| Error Boundary | Class component with `componentDidCatch` | Catch and handle rendering errors |
| React.lazy | `const Page = lazy(() => import("./Page"))` | Code-split components |
| Suspense | `<Suspense fallback={<Spinner />}>` | Show fallback while lazy component loads |
| Testing | `render(<Component />)` + `screen.getByText()` | Verify component behavior |

---

## Final File Inventory

### All files created across 6 weeks

```
frontend/
├── .env.example                                    # Week 1
├── .dockerignore                                   # Week 6
├── Dockerfile                                      # Week 6
├── index.html                                      # Week 1 (Vite default)
├── nginx.conf                                      # Week 6
├── package.json                                    # Week 1
├── vite.config.js                                  # Week 1 (updated Week 2, 6)
├── public/
│   └── favicon.ico                                 # Week 1
├── src/
│   ├── main.jsx                                    # Week 1
│   ├── App.jsx                                     # Week 1 → 3 → 5 (evolves)
│   ├── api/
│   │   ├── client.js                               # Week 2
│   │   ├── health.js                               # Week 2
│   │   ├── search.js                               # Week 3
│   │   ├── chat.js                                 # Week 4
│   │   ├── agent.js                                # Week 5
│   │   ├── synthesis.js                            # Week 5
│   │   └── memory.js                               # Week 5
│   ├── components/
│   │   ├── common/
│   │   │   ├── LoadingSpinner.jsx                  # Week 1
│   │   │   ├── ErrorMessage.jsx                    # Week 1
│   │   │   ├── Badge.jsx                           # Week 1
│   │   │   └── ErrorBoundary.jsx                   # Week 6
│   │   ├── layout/
│   │   │   ├── Navbar.jsx                          # Week 1 → 5 (add Link)
│   │   │   ├── Sidebar.jsx                         # Week 1
│   │   │   ├── StatusBar.jsx                       # Week 1 → 2 (make live)
│   │   │   └── Layout.jsx                          # Week 1 → 5 (add Outlet)
│   │   ├── health/
│   │   │   ├── ServiceStatusCard.jsx               # Week 2
│   │   │   └── HealthDashboard.jsx                 # Week 2
│   │   ├── search/
│   │   │   ├── SearchBar.jsx                       # Week 3
│   │   │   ├── FilterPanel.jsx                     # Week 3
│   │   │   ├── PaperCard.jsx                       # Week 3
│   │   │   ├── SearchResults.jsx                   # Week 3
│   │   │   └── Pagination.jsx                      # Week 3
│   │   ├── chat/
│   │   │   ├── ChatPanel.jsx                       # Week 4
│   │   │   ├── ChatInput.jsx                       # Week 4
│   │   │   ├── ChatMessage.jsx                     # Week 4
│   │   │   └── SourceCard.jsx                      # Week 4
│   │   ├── agent/
│   │   │   └── ReasoningTrace.jsx                  # Week 5
│   │   ├── synthesis/
│   │   │   ├── SynthesisForm.jsx                   # Week 5
│   │   │   ├── ContradictionCard.jsx               # Week 5
│   │   │   └── FindingsList.jsx                    # Week 5
│   │   └── memory/
│   │       ├── MemoryCard.jsx                      # Week 5
│   │       └── MemorySidebar.jsx                   # Week 5
│   ├── context/
│   │   └── SettingsContext.jsx                     # Week 5
│   ├── hooks/
│   │   ├── useChat.js                              # Week 4
│   │   └── useLocalStorage.js                      # Week 5
│   ├── pages/
│   │   ├── HomePage.jsx                            # Week 1
│   │   ├── HealthPage.jsx                          # Week 1 → 2 (make live)
│   │   ├── SearchPage.jsx                          # Week 3
│   │   ├── ChatPage.jsx                            # Week 4 → 5 (add agent)
│   │   ├── SynthesisPage.jsx                       # Week 5
│   │   └── NotFoundPage.jsx                        # Week 5
│   ├── utils/
│   │   ├── constants.js                            # Week 1
│   │   └── formatters.js                           # Week 3
│   └── styles/
│       └── index.css                               # Week 1
└── tests/
    ├── setup.js                                    # Week 6
    ├── components/
    │   ├── LoadingSpinner.test.jsx                  # Week 6
    │   ├── Badge.test.jsx                           # Week 6
    │   ├── PaperCard.test.jsx                       # Week 6
    │   ├── SearchBar.test.jsx                       # Week 6
    │   ├── ChatMessage.test.jsx                     # Week 6
    │   ├── ChatInput.test.jsx                       # Week 6
    │   └── HealthDashboard.test.jsx                 # Week 6
    └── hooks/
        ├── useChat.test.js                          # Week 6
        └── useLocalStorage.test.js                  # Week 6
```

**Total**: ~45 files across 6 weeks.

---

## Week-by-Week Summary

| Week | Focus | React Concepts | Backend Dependency | Files |
|------|-------|---------------|-------------------|-------|
| **1** | React Foundations & Project Shell | JSX, Components, Props, Children | None | ~12 |
| **2** | API Integration & Health Dashboard | useState, useEffect, Conditional rendering | Backend Week 1 | ~5 |
| **3** | Search Interface | Controlled forms, Events, Lifting state, Lists | Backend Weeks 3-4 | ~8 |
| **4** | Chat Interface & Streaming | useRef, useReducer, Custom hooks, SSE, Cleanup | Backend Week 5 | ~7 |
| **5** | Routing, Agent Mode & Synthesis | React Router, Context, useContext, Lazy list management | Backend Weeks 7-8 | ~12 |
| **6** | Production Polish & Deployment | Error Boundaries, Lazy loading, Testing, Docker | All backend services | ~12 |

---

## Design Principles

1. **Learn fundamentals first** — No shortcuts. Understand `useState` before `useReducer`. Understand props before Context.
2. **Build real features** — Every concept is learned by building a real PaperLens feature, not toy examples.
3. **Components are functions** — No class components (except ErrorBoundary). Functions + hooks = modern React.
4. **Composition over inheritance** — Build complex UIs by composing simple components.
5. **Data flows down** — Parent → child via props. If siblings need the same data, lift state up.
6. **UI = f(state)** — The UI is always a function of the current state. Change state → React re-renders.
7. **Colocation** — Keep state as close to where it's used as possible. Don't globalize everything.
8. **Test behavior, not implementation** — Test what the user sees, not internal state or methods.
