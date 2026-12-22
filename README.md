# AgentForge

**A multi-agent system that turns a short spec into a tested FastAPI service.** A Planner, Coder, Tester and Reviewer agent work in a LangGraph loop, tests run in a locked-down Docker sandbox, and a human approves the result from a live web dashboard. Everything runs locally on a 6 GB laptop GPU.

![AgentForge run page](docs/screenshots/run-page.png)

## Results

Evaluated on 10 small API specs (todo, notes, books, cart, users, URL shortener, temperature converter, inventory, tasks, counter), fully automated, using `qwen3.5:4b` through Ollama on an RTX 3050 (6 GB).

| Metric | Result |
| --- | --- |
| Specs where all tests pass | **7 / 10 (70%)** |
| Passed on the first attempt | 5 |
| Fixed by the retry loop | 2 |
| Approved by the Reviewer agent | 7 / 10 |
| Crashed runs | 0 |
| Average attempts per spec | 1.9 |
| Average time per spec | 3.6 min |

Full per-spec results: [`evals/results/`](evals/results/). These numbers come from one run; small local models are not fully deterministic, and in earlier runs `counter_api` passed and `tasks_api` failed.

**What the evals changed.** The first eval run had 4 of 10 runs crash: the 4B model sometimes returned only whitespace when asked for JSON, for several minutes at a time. Capping output length, retrying with a slightly higher temperature, and adding safe fallbacks took crashes to 0 and cut a typical run from about 4–7 minutes to under 2.

**Why the 3 failures failed:**
- `users_api`: `main.py` used a model in a type hint before defining it, so the module failed to load. The Coder received the exact `NameError` three times and repeated the bug each time, a capacity limit of a 4B model.
- `converter_api`: tests expected wrong conversion values, and the Coder repeated them across attempts.
- `counter_api`: three assertions kept failing across attempts.

Prompts were deliberately not tuned to these specific failures, so the numbers reflect general behaviour rather than an overfit eval.

## How it works

```mermaid
flowchart TD
    UI["Next.js dashboard<br/>login, live timeline, approve"] -->|"POST /runs, approve"| API["FastAPI server<br/>REST + WebSocket"]
    API -->|"live steps"| UI
    API --> DB[("Postgres<br/>users, runs, steps")]
    API -->|"runs in background"| P

    subgraph Loop["LangGraph agent loop"]
        P[Planner] --> C[Coder]
        C --> T[Tester]
        T -->|"tests pass"| R[Reviewer]
        T -->|"tests fail"| C
        R -->|"rejected"| C
        R -->|"approved"| H[Human approval]
    end

    P & C & R -.-> LLM["Ollama<br/>qwen3.5:4b"]
    C -.->|"write_file"| MCP["MCP filesystem<br/>workspace/ only"]
    T -.->|"pytest"| SB["Docker sandbox<br/>no network, read-only"]
```

1. You type a spec in the dashboard and click **Run agents**.
2. The **Planner** turns the spec into a structured list of files (Pydantic structured output).
3. The **Coder** writes each file through an **MCP filesystem server** limited to `workspace/`. Each file sees the code of the files written before it, so they fit together.
4. The **Tester** runs pytest inside a **Docker container** with no network, 512 MB memory, 1 CPU, a process limit, a read-only filesystem and a 120-second timeout.
5. If tests fail, the Coder gets its previous code **plus the pytest output** and fixes it. If tests pass, the **Reviewer** checks the code against the spec and can send it back with notes. Both loops share a limit of 3 attempts.
6. The graph pauses with a LangGraph **`interrupt`**. You see the code and click **Approve** or **Reject**.

Every step is saved to Postgres and streamed to the browser over a **WebSocket**, so you watch the agents work live, and a page opened late replays the full history.

## Tech stack

| Area | Tools |
| --- | --- |
| Agents | LangGraph, LangChain, Model Context Protocol (MCP), Ollama (`qwen3.5:4b`) |
| Backend | FastAPI, SQLAlchemy (async), PostgreSQL, WebSockets, JWT (PyJWT, Argon2) |
| Sandbox | Docker |
| Frontend | Next.js 16 (App Router), TypeScript, Tailwind CSS |
| Observability | LangSmith tracing |

## Design decisions

- **A feedback loop instead of more prompt rules.** Early runs each surfaced a different bug (files that disagreed with each other, a request body read from the query string, invalid test client calls). Feeding the real pytest output back to the Coder fixes whole classes of bugs instead of one per prompt rule.
- **One tool for the Coder.** With all 18 filesystem tools, the 4B model wandered and looped. Restricting it to `write_file` stopped that.
- **Untrusted code never touches the host.** Generated tests only run in the Docker sandbox.
- **Test isolation by contract.** Generated apps must expose `reset_state()`, and generated tests call it from an autouse pytest fixture, so tests no longer depend on run order.
- **Always end at a human.** Whether tests pass or the 3 attempts run out, a person makes the final call.
- **Known tradeoff:** graph checkpoints are kept in memory, because the Postgres checkpointer's driver cannot run on Windows' default async event loop, which the MCP subprocess needs. Runs and steps are still saved in Postgres; a run paused for approval does not survive a server restart and is marked `interrupted`.

## Run it locally

**Requirements:** Python 3.12 with [uv](https://docs.astral.sh/uv/), Node.js 20+, Docker Desktop, [Ollama](https://ollama.com).

```bash
# 1. Model and database
ollama pull qwen3.5:4b
docker compose up -d
docker build -t agentforge-sandbox ./sandbox

# 2. Settings: copy .env.example to .env and fill in the values
#    (generate JWT_SECRET with: python -c "import secrets; print(secrets.token_urlsafe(48))")

# 3. Backend (terminal 1)
cd backend
uv sync
uv run uvicorn app.server:app --port 8000

# 4. Frontend (terminal 2)
cd frontend
npm install
npm run dev
```

Open http://localhost:3000, sign up, and click **Run agents**.

**Run the evals** (stop the backend first; both use the same workspace and GPU):

```bash
cd backend
uv run python -m scripts.run_evals            # all specs
uv run python -m scripts.run_evals todo_api   # one spec
```

**Run one spec from the command line:**

```bash
cd backend
uv run python -m app.main ../evals/specs/todo_api.md
```

## Project structure

```
agentforge/
├── backend/
│   ├── app/
│   │   ├── agents/        # state, graph, llm, prompts/, nodes/ (planner, coder, tester, reviewer, human)
│   │   ├── tools/         # MCP client, Docker sandbox runner
│   │   ├── core/          # background runner, event bus, security (JWT, hashing)
│   │   ├── api/routes/    # auth, runs, websocket
│   │   ├── db/            # SQLAlchemy models and session
│   │   ├── server.py      # FastAPI app
│   │   └── main.py        # command-line runner
│   └── scripts/run_evals.py
├── frontend/              # Next.js dashboard
├── sandbox/Dockerfile     # test container image
├── evals/specs/           # 10 evaluation specs
└── docker-compose.yml     # Postgres
```

## Future work

- Postgres checkpointer so paused runs survive restarts (run the backend in Linux/Docker)
- A job queue with one workspace per run, for parallel runs
- httpOnly cookie auth instead of a token in browser storage
- GitHub MCP integration so approved runs open a pull request
- An API model for the Coder, compared against the local model on the same evals
