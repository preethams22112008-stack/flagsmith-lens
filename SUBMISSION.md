# Toggle Wars Hackathon Submission — Track 03

## Project Name
**Flagsmith Lens** — The Developer Toolbelt and Terminal UI for Self-Hosted Flagsmith

## Target Track & Prize
* **Track 03:** Build on Open Source Flagsmith
* **Prize Category:** PlayStation 5 + GTA VI Bundle

---

## 1. Executive Summary
Self-hosting Flagsmith gives engineering teams total data sovereignty and edge speed via the Rust Edge Proxy. However, developer workflow often encounters friction: constant browser switching to toggle flags, untyped flag strings causing typos, and technical debt from ghost and dead flags.

**Flagsmith Lens** provides an open-source terminal companion:
- **Interactive Terminal UI (`lens tui`):** Switch environments (`Tab`), toggle flags live (`Space`), filter (`/`), and edit values without leaving the terminal.
- **AST Codebase Drift Scanner (`lens audit`):** Detects **Ghost Flags** (queried in code but missing from Flagsmith) and **Dead Flags** (100% rolled out technical debt).
- **Type-Safe Code Generation (`lens codegen`):** Emits strict TypeScript declarations (`flags.d.ts`) preventing misspelled keys at compile time.
- **Self-Hosted Docker Stack (`lens docker init`):** Generates a complete setup containing Flagsmith Core (PostgreSQL) and the high-performance Rust Edge Proxy.

---

## 2. Architecture & Components
1. **Core & Edge Layer:** PostgreSQL 15 + Flagsmith Core + Rust Edge Proxy (`flagsmith/edge-proxy-rs`).
2. **Developer Interface:** Textual / Rich TUI with keyboard-driven workflows.
3. **Static Analysis Engine:** AST scanner targeting TypeScript, JavaScript, and Python flag invocations.
4. **Type Generator:** Transforms Flagsmith environment schemas into strongly typed unions and helper functions.

---

## 3. Quick Run Instructions

```bash
# Clone the repository
git clone <YOUR_REPO_URL>
cd flagsmith-lens

# Install with uv
uv sync

# Launch the interactive Terminal UI
uv run lens tui

# Run codebase audit on the sample application
uv run lens audit --dir sample-app

# Generate strict TypeScript types
uv run lens codegen --lang ts

# Run automated test suite
uv run pytest -v
```

---

## 4. Video Demo Walkthrough
* **Direct Video Player (GitHub):** [Watch flagsmith_lens_demo.mp4 on GitHub](https://github.com/preethams22112008-stack/flagsmith-lens/blob/main/flagsmith_lens_demo.mp4)
* **Raw Video Download / Stream:** [flagsmith_lens_demo.mp4](https://github.com/preethams22112008-stack/flagsmith-lens/raw/main/flagsmith_lens_demo.mp4)
* **Duration:** 1 minute 45 seconds (Full 1080p with neural voiceover narration)

---

## 5. Tech Stack
- **Language:** Python 3.12
- **TUI Framework:** Textual & Rich
- **CLI Framework:** Typer
- **HTTP Client:** HTTPX
- **Infrastructure:** Docker Compose, PostgreSQL 15, Rust Edge Proxy
- **Testing:** Pytest & pytest-asyncio
