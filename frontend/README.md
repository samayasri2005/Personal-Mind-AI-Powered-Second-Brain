# PersonalMind Frontend: Client Cockpit & UI System

A beautiful, modern, high-productivity React frontend for the PersonalMind AI Second Brain. Built with TypeScript, Vite, Tailwind CSS, and shadcn/ui, it implements real-time client-side interactive graphing, Pomodoro Focus Mode, task management, and RAG chat.

---

## 🛠️ Tech Stack

*   **Core:** React 18 (Hooks, state, context) & TypeScript.
*   **Build Tool:** Vite (fast hot module reloading & build bundling).
*   **Styling:** Tailwind CSS & Tailwind Animate.
*   **Components:** shadcn/ui library (Radix UI primitives).
*   **Animations:** Framer Motion (page transitions, hover-lifts, status indicators).
*   **Routing:** React Router DOM (v6 Client-Side Routing).
*   **Data Fetching:** TanStack Query / native Fetch wrapper mapped to FastAPI.

---

## 🎨 DESIGN SYSTEM & COMPONENT ARCHITECTURE

### 1. Reusable Component Tree
```
src/
├── components/
│   ├── chat/
│   │   ├── ChatBubble.tsx      # Chat bubble for User/Assistant messages
│   │   ├── ChatInput.tsx       # Prompt textarea input with Ctrl+Enter triggers
│   │   └── SourcePanel.tsx     # Cites referenced documents with links
│   ├── knowledge/
│   │   ├── DocumentCard.tsx    # Card representation showing type & PARA type
│   │   └── DocumentPreviewModal.tsx # Document text and deletion trigger
│   ├── layout/
│   │   ├── AppLayout.tsx       # Global wrap grid
│   │   └── AppSidebar.tsx      # Navigation sidebar with indicators
│   ├── tasks/
│   │   └── TaskTable.tsx       # GTD task rows with category switches
│   └── ui/
│       ├── button.tsx, dialog.tsx, input.tsx, card.tsx, tabs.tsx
│       ├── activity-item.tsx   # Visual activity logs
│       ├── focus-mode.tsx      # Pomodoro overlay timer
│       ├── welcome-tour.tsx    # Interactive onboarding walkthrough
│       └── neural-background.tsx # Floating interactive canvas particles
```

### 2. Design System Details
*   **Theme Provider:** ThemeProvider handles Dark and Light themes, stored in `localStorage` (`personalmind-theme`).
*   **Glassmorphism Layout:** Uses Tailwind’s `backdrop-blur-xl`, `bg-background/80`, and translucent borders (`border-border/50`) to create a sleek layout.
*   **Animations:** Uses Framer Motion for:
    *   *Floating Orbs:* Slow floating gradients in the dashboard background.
    *   *Neural Network Background:* Canvas particle connection physics.
    *   *Page entry transitions:* Subtle slide-and-fade triggers.

---

## 🔌 API INTEGRATION & DATA FETCHING

The application is connected to the FastAPI endpoints defined in [api.ts](file:///Users/srivarun/Downloads/AI%20Second%20Brain/AI-Second-Brain-main/frontend/src/lib/api.ts):
```typescript
const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';
```

### Key API Mappings:
*   `getDashboard()` -> `/dashboard/stats` (fetches counts and recent neural activities).
*   `getTasks()` -> `/tasks` (loads tasks organized into categories: Today, Upcoming, Overdue, Done).
*   `getGraph()` -> `/graph` (returns node array and links for the physics visualization).
*   `askBrain()` -> `/ask` (posts queries for RAG context execution).
*   `uploadDocument()` -> `/upload_doc` (posts FormData binaries).

---

## ⚡ CUSTOM PHYSICS KNOWLEDGE GRAPH ENGINE

The [KnowledgeGraph.tsx](file:///Users/srivarun/Downloads/AI%20Second%20Brain/AI-Second-Brain-main/frontend/src/pages/KnowledgeGraph.tsx) uses a custom mathematical physics engine written directly in React, updating via `setInterval` every 100ms:

```
              Repulsion Force (from all other nodes)
                     <-----+----->
                           |
                 Attraction Force (along links)
                     +-----+-----+
                           |
                           v
              Center Force (toward x=50, y=50)
                           |
                           v
               Friction Dampening (vel * 0.9)
                           |
                           v
             Bound Constraints (10 <= x, y <= 90)
```

### Physics Formulas Implemented:
*   **Repulsion:** Evaluates distance between all node pairs. Pushes overlapping nodes away:
    $$F_r = \frac{K_r}{\text{dist}^2 + 1} \quad (K_r = 100)$$
*   **Attraction:** Evaluates linked nodes and pulls them closer together:
    $$F_a = \text{diff} \times K_a \quad (K_a = 0.02)$$
*   **Centering:** Pulls all nodes toward the canvas coordinates $(50, 50)$ with a minor coefficient ($0.005$).
*   **Dampening:** Friction factor ($0.9$) prevents continuous oscillations.
*   **Node Customization:** Displays SVG `<foreignObject>` items with custom icons and coloring based on source metadata (GitHub, Slack, Todoist, Gmail, Notion).

---

## 🚀 Getting Started

1.  Configure the backend endpoint URL in `.env`:
    ```env
    VITE_API_URL=http://localhost:8000
    ```

2.  Install dependencies:
    ```bash
    npm install
    ```

3.  Launch the Vite developer server:
    ```bash
    npm run dev
    ```

4.  Compile the production asset bundle:
    ```bash
    npm run build
    ```
