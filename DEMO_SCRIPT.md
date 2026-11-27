# 🎬 2-Minute Demo Video Script (Track 03 Submission)

Use this step-by-step recording guide when recording your 2 to 3-minute submission video on **Loom**, **OBS**, or **YouTube**.

---

### Timing Breakdown

| Timestamp | Screen to Show | What to Say (Script) |
|---|---|---|
| **0:00 - 0:25** | VS Code / Terminal with `README.md` | *"Hi everyone! This is Flagsmith Lens — an open-source developer toolbelt and Terminal UI built for developers self-hosting Flagsmith. When teams self-host Flagsmith for low latency, switching between code and browser tabs to toggle flags or check values creates friction, and undeclared flag calls lead to silent runtime bugs. Flagsmith Lens solves this directly in your terminal."* |
| **0:25 - 0:55** | Terminal running `uv run lens tui` | *"Let's launch the Terminal UI with `uv run lens tui`. Here we see all our flags across Development, Staging, and Production. With `Tab`, we switch environments instantly. We can hit `/` to filter flags in real time. And with one tap of the `Spacebar`, we toggle any flag immediately via the Flagsmith API — zero browser tabs needed. We can also hit `e` to edit remote config values in an interactive modal."* |
| **0:55 - 1:25** | Terminal running `uv run lens codegen --lang ts` | *"Next is Type Safety. Normally, developers query flags using raw strings, which causes silent typo bugs in production. Running `uv run lens codegen --lang ts` extracts our live Flagsmith environment schema and generates strict TypeScript declarations in `flags.d.ts`. Now, our code editor autocompletes every flag key and flags typos at compile time."* |
| **1:25 - 1:55** | Terminal running `uv run lens audit --dir sample-app` | *"Now let's run our Codebase Drift Scanner with `uv run lens audit`. It parses the AST of our codebase. Notice how it instantly caught two critical issues: first, a Ghost Flag — where code queries a flag that doesn't exist in Flagsmith; and second, a Dead Flag — an old flag enabled 100% everywhere that is ready for cleanup."* |
| **1:55 - 2:20** | Terminal running `uv run lens docker init` & `uv run pytest` | *"Finally, running `uv run lens docker init` generates our production-ready self-hosted stack bundling Flagsmith Core with the sub-millisecond Rust Edge Proxy. Running `uv run pytest` runs our test suite with 100% pass rate. Flagsmith Lens makes self-hosting Flagsmith a seamless, type-safe developer experience."* |

---

### Video Checklist Before Uploading
- [ ] Recorded in 1080p.
- [ ] Terminal font size is clear and readable (zoom in 1-2 levels).
- [ ] Audio is crisp and clear.
- [ ] Length is between **2:00 and 3:00 minutes** (do not exceed 3 minutes).
- [ ] Video visibility is set to **Public** or **Unlisted** (if using YouTube or Loom).
