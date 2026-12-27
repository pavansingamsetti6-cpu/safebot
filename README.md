# Safebot — Full Workflow and Architecture

Safebot is a full‑stack AI chat application with a ChatGPT‑style UI, structured answers, safety filtering, rating/reuse flows, and a separate chat history database.

- Backend: FastAPI, SQLAlchemy, SQLite
- Frontend: Next.js/React (App Router)
- Embeddings: sentence-transformers/all-mpnet-base-v2
- Accuracy estimation: DuckDuckGo snippets + embedding similarity


## Quick start

1) Backend
- Python 3.10+
- Create venv and install deps (example)
  - pip install -r requirements.txt
- Configure backend/.env (already provided example)
- Run
  - uvicorn backend.app.main:app --host 127.0.0.1 --port 8004 --reload

2) Frontend
- Node 18+
- cd frontend && npm install && npm run dev
- Open http://localhost:3000


## High-level data flow

1. User asks a question from the UI.
2. Frontend calls POST /chat with the question and optional conversation_id.
3. Backend pipeline:
   - Pre-safety check blocks disallowed input early.
   - Semantic search checks for a 5‑star canonical match; if found, returns it (with accuracy ensured).
   - Otherwise, optional guidance (4‑star) is retrieved to steer the LLM.
   - The model generates an answer.
   - Post-safety check validates the output.
   - Structured formatting transforms first‑generation answers into step‑wise, category‑specific sections.
   - Optional accuracy estimation compares answer against internet snippets.
   - Response is stored (text + accuracy) and embedded for future reuse.
   - Conversation history is updated in a separate history DB (user/assistant messages, response_id, accuracy).
4. Frontend renders the assistant message, with rating stars for messages that have a response_id.
5. User can rate:
   - 5‑star: stored as canonical; future similar questions will reuse it directly.
   - 4‑star: stored as guidance; used to steer future generations.
   - ≤3‑star: triggers inline regeneration; original message is replaced with the regenerated answer.


## Key components and responsibilities

### Backend (backend/app)

- main.py
  - FastAPI app setup, CORS, routers include
  - Creates chat history tables at startup

- routers/chat.py
  - POST /chat
    - Ensures a conversation exists in history DB and logs the user message
    - Pre-safety filter
    - Semantic similarity search (canonical 5‑star)
    - Guidance fetch (4‑star)
    - Calls model_service.generate_answer
    - Post-safety filter
    - formatting_service.format_answer → step‑wise, category-based formatting
    - accuracy_service.estimate_accuracy (optional)
    - Saves app DB response (text + accuracy) + embedding
    - Logs assistant message to history DB with response_id and accuracy
    - Returns ChatResponse with response_id, conversation_id
  - POST /regenerate (≤3‑star path in feedback flow)
    - Generates a new answer, computes regenerated_accuracy, stores a new response row

- routers/history.py
  - POST /conversations — create a new conversation
  - GET /conversations?limit=&offset= — list (pagination)
  - GET /conversations/{id} — messages in a conversation
  - PATCH /conversations/{id} — rename
  - DELETE /conversations/{id} — delete

- services/
  - model_service.py
    - Calls LLM provider (Hugging Face router by default)
    - Sanitizes answers while preserving fenced code blocks (```...```)
  - formatting_service.py
    - detect_category(question)
    - format_answer(question, answer)
      - Produces step‑wise sections and bullets per category:
        - person: Summary, Personal details, Notable works, Awards
        - movie: Overview, Cast, Release & reception
        - place: Overview, Location & key facts, History & landmarks
        - product: Summary, Key features, Pros/cons
        - programming: Definition, Key points, Examples, Gotchas
      - Fallback: bulletize paragraphs for general topics
  - safety_service.py
    - Pre and post checks using blacklist/whitelist keywords from .env
  - semantic_service.py
    - Embeddings, semantic search for similar Q
    - Threshold controlled by SEMANTIC_SIM_THRESHOLD
  - accuracy_service.py
    - Fetches DuckDuckGo result snippets (lite HTML)
    - Encodes answer and snippets; cosine similarity; returns max(sim)*100 rounded to 2 decimals
  - guidance_service.py
    - Retrieves 4‑star feedback guidance for similar questions
  - db_service.py
    - CRUD for main app DB: responses, feedback, embeddings
  - history_service.py
    - CRUD for chat history DB (conversations/messages)
    - add_message stores role, content, response_id, accuracy

- databases
  - database/app.db — main app DB (responses, ratings, embeddings, etc.)
  - database/history.db — chat history DB (conversations, messages)

- schemas.py
  - ChatRequest(question, conversation_id?)
  - ChatResponse(response_id, question, answer, accuracy?, conversation_id?)
  - ConversationCreate, ConversationItem, MessageItem (includes response_id, accuracy)

- config.py
  - Reads .env settings
  - Flags: ENABLE_STRUCTURED_ANSWERS, ENABLE_ACCURACY_CHECK, etc.


## Frontend (frontend/)

- app/layout.tsx
  - Global CSS import, metadata (title: Safebot)

- app/page.tsx
  - Chat layout with a left history sidebar and a main chat panel
  - Floating chevron toggle (icon‑only) to open/close the sidebar
  - Sidebar slide animation; state stored in localStorage; Ctrl+B shortcut

- components/Sidebar.tsx
  - Lists conversations with hover kebab (⋯) menu
  - Actions: Rename (inline), Delete; click‑away/Escape to dismiss menu

- components/ChatWindow.tsx
  - Manages conversation flow
  - Loads messages from history when selecting a conversation
  - Renders user/assistant bubbles; preserves code blocks
  - Code blocks render in a black “code card” with language header + Copy button
  - First bot messages show star rating (when response_id available)
  - New chat welcome bubble (centered)

- app/globals.css
  - Full‑height flex layout
  - ChatGPT‑style bubbles and black code cards
  - Sidebar slide animation and kebab menu styling
  - Floating toggle styles; top/left padding to avoid overlap


## Algorithms and logic in responses

1) Safety filtering
- Pre‑check: Reject prompts containing disallowed terms (from SAFETY_BLACKLIST) unless whitelisted context is detected
- Post‑check: Reject/replace generated answers that include disallowed content

2) Semantic reuse (5‑star canonical)
- Encode incoming question
- Search embeddings for similar past questions (cosine similarity)
- If similarity ≥ threshold and rating == 5, reuse that canonical answer
- If reused and accuracy is missing, compute on the fly

3) 4‑star guidance
- Retrieve best matching 4‑star guidance text
- Include it in the prompt/context to steer the model

4) Generation and sanitization
- Call model provider (Hugging Face router by default)
- Sanitize answer:
  - Preserve fenced code blocks (```lang ...```)
  - Clean repetition/near‑duplicates in non‑code segments
  - Collapse whitespace, cap length

5) Structured formatting (first generation only)
- Detects category from the question
- Builds numbered section headings with bullet points for clarity
- Non‑category queries: paragraphs → bullets

6) Accuracy estimation (optional)
- Fetch up to MAX_SEARCH_RESULTS web snippets (DuckDuckGo lite)
- Encode snippets and the answer
- Compute cosine similarity; take max(sim) × 100 → accuracy score


## Feature toggles and configuration

- ENABLE_STRUCTURED_ANSWERS=true — enable step‑wise formatting
- ENABLE_ACCURACY_CHECK=true — enable web‑based accuracy estimation
- SEMANTIC_SIM_THRESHOLD=0.75 — similarity threshold for reuse/guidance
- SEARCH_PROVIDER=duckduckgo — snippet source
- MAX_SEARCH_RESULTS=3 — web snippet count
- SAFETY_BLACKLIST/SAFETY_WHITELIST — keyword filters


## Endpoints reference (selected)

- POST /chat
  - Body: { question: string, conversation_id?: number }
  - Returns: { response_id, question, answer, accuracy?, conversation_id? }

- POST /feedback (stars)
  - 5‑star → mark canonical (reused for future)
  - 4‑star → store guidance
  - ≤3‑star → inline regenerate; returns regenerated_answer and regenerated_accuracy

- POST /conversations
- GET /conversations?limit=&offset=
- GET /conversations/{id}
- PATCH /conversations/{id}
- DELETE /conversations/{id}


## Operational notes

- Two SQLite DBs are used: app.db (responses/embeddings) and history.db (conversations/messages)
- History messages store assistant message metadata: response_id and accuracy to support UI stars
- Frontend “accuracy” can be hidden independently (currently hidden by design)


## Troubleshooting

- Stars not showing for the first answer
  - Ensure backend stores response_id and that history endpoint returns it; refresh conversation after updates
- Code blocks not rendering in black cards
  - Make sure answers include fenced code (```lang), and sanitizer preserves fences
- Sidebar doesn’t stay hidden between reloads
  - Check localStorage (key: safebot:showSidebar)


## License

Internal/demo project. Replace with your preferred license.
"# safebot" 
