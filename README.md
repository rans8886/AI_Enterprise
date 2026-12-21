# AI_Enterprise

A personal learning workspace for applied AI — prompt engineering, agent skills, MCP servers,
and AI-assisted tooling. Each topic lives in its own numbered folder, and the tooling here is
written to be shared with other QA and Dev folks rather than kept to myself.

> Repository: <https://github.com/rans8886/AI_Enterprise>

## Projects

| Folder | What it is | State |
| --- | --- | --- |
| [`001_LLM_BASIC`](./001_LLM_BASIC) | Grounding rules for LLM output: `ANTI-HALLUCINATION.rules.md` restricts a model to supplied input only, requires every assertion to be traceable, labels inferences, and fixes the output format. | Notes |
| [`002_Prompt_Engineering`](./002_Prompt_Engineering) | A worked breakdown of the **RICE POT** prompt framework (Role, Instructions, Context, Example, Parameters, Output, Tone) applied to a Salesforce login-automation brief — including what each layer demands and the constraints that matter. | Notes |
| [`003_Local_TC_Generator`](./003_Local_TC_Generator) | **Local TC Generator** — spec and prompt set for a two-screen Streamlit app that turns a Jira ticket ID into test-case drafts: credentials and provider live in a Settings screen, generation runs on a local Ollama model (`gemma3:1b`) with Groq as an explicit fallback, and the output follows the markdown template in `templates/`. Includes the original brief, the RICE POT rewrite, and the template the LLM fills. | Prompts / spec |
| [`005_MCP_Create_Vibe`](./005_MCP_Create_Vibe) | **TestCreator MCP** — a shareable [FastMCP](https://gofastmcp.com) server that turns 5,000 VWO test cases into a grounded, queryable library, with guard-railed tooling for authoring new cases in the same house style. | Runnable |
| [`006_JobTrackerAI`](./006_JobTrackerAI) | **Job Tracker** — a local-first Kanban board for job applications. React + Vite + Tailwind, all data in IndexedDB, no backend. | Runnable |
| [`007_AI_Agents`](./007_AI_Agents) | Agent prompt library — currently **B.L.A.S.T.** (Blueprint, Link, Architect, Stylize, Trigger), a master system prompt that forces discovery questions and a JSON data schema before any code is written, plus the kickoff prompt used to drive a Jira → test-plan agent through it. | Prompts |
| [`013_MCP_Basics`](./013_MCP_Basics) | MCP fundamentals: the host / client / server split, and the tools (actions) vs. resources (read-only) vs. prompts (reusable recipes) model. | Notes |
| [`SKILL`](./SKILL) | Agent Skills research: where `SKILL.md` packages are discovered by each coding agent (Claude Code, Cursor, Copilot, Kiro, OpenCode, …) and why `.agents/skills` is the portable choice. | Notes |
| [`16_AI_Agent_CrewAI`](./16_AI_Agent_CrewAI) | CrewAI architecture: how a **crew** coordinates **tasks** carried out by **agents**, and how the parts map to Python. Covers the agent (`role`, `goal`, `backstory`, `tools`, `llm`), the task (`description`, `expected_output`, `context`), the crew and its sequential vs. hierarchical process, and an end-to-end requirements → draft → review → proposed-test-cases sketch. | Notes (diagrams) |

## Repository structure

```text
AI_Enterprise/
├── .gitignore                            # venvs, OS cruft, and local credentials
├── .mcp.json                             # MCP server registrations shared by every host
├── .commandcode/                         # Command Code agent configuration
│   ├── settings.json                     # permissions
│   ├── skills/
│   │   └── testplan-create/              # Agent Skill (SKILL.md + references/assets)
│   └── taste/                            # coding preferences learned from sessions
│
├── 001_LLM_BASIC/
│   └── ANTI-HALLUCINATION.rules.md
├── 002_Prompt_Engineering/
│   └── RICE POT Prompt.md
├── 003_Local_TC_Generator/               # Local TC Generator — prompts / spec only
│   ├── src/pages/
│   │   ├── Prompt.md                     # original build brief (verbatim)
│   │   ├── Finetune_Prompt.md            # same brief rewritten as RICE POT
│   │   └── Application_Screenshot.jpg
│   └── templates/
│       └── testcase_creator.md           # strict markdown table the LLM must fill
├── 007_AI_Agents/
│   └── Test-Plan-Agent-BLAST/
│       ├── BLAST.md                      # B.L.A.S.T. master system prompt
│       └── Prompt_Used.md                # kickoff prompt: Jira ID -> test plan
├── 013_MCP_Basics/
│   └── MCP_Docs.md
├── SKILL/
│   ├── SKILL_FILE_PATH.md                # per-agent SKILL.md locations
│   └── SkillDefination.png
│
├── 005_MCP_Create_Vibe/                  # TestCreator MCP — Python / FastMCP
│   ├── Objective.md                      # original brief
│   ├── 01_TestCreatorMCP.plan.md         # implementation plan
│   ├── README.md                         # full docs + corpus statistics
│   ├── pyproject.toml / uv.lock / .python-version
│   ├── data/
│   │   └── vwo_5000_test_cases.csv       # the corpus — source of truth, never modified
│   ├── docs/
│   │   ├── SHARING.md                    # per-host setup
│   │   └── TOOL_REFERENCE.md             # every tool and its filters
│   ├── src/testcreator_mcp/              # server, query, coverage, validate, render, drafts
│   └── tests/                            # 78 tests (build, query, coverage, validate, server)
│
├── 006_JobTrackerAI/                     # Job Tracker — React / Vite
│   ├── README.md                         # data model + feature notes
│   ├── prompt.md                         # the build prompt
│   ├── index.html / vite.config.js / .oxlintrc.json
│   ├── public/
│   │   └── favicon.svg
│   └── src/
│       ├── App.jsx, main.jsx, db.js, constants.js, index.css
│       ├── components/                   # Board, Column, JobCard, JobForm, Toolbar, dialogs, Icons
│       ├── hooks/                        # useJobs (CRUD + ordering), useTheme
│       └── lib/                          # dates, job record helpers
│
└── 16_AI_Agent_CrewAI/                   # CrewAI architecture — diagrams
    ├── crew-arch.png                     # full diagram: agents, tasks, crew, process
    ├── image-simple.png                  # crew → agents + tasks → CrewOutput
    ├── image (9).png                     # hand-drawn agents/tasks sketch
    └── .commandcode/                     # per-project agent settings + taste
```

The corpus CSV is committed; only generated artefacts (`data/*.db`, `node_modules/`, `dist/`,
`.venv/`, `venv/`) are gitignored.

## Running the projects

### TestCreator MCP (`005_MCP_Create_Vibe`)

```bash
cd 005_MCP_Create_Vibe
uv sync                          # uv fetches Python 3.12 and installs fastmcp
uv run testcreator-build-index   # CSV -> data/testcases.db (also auto-built on first start)
uv run testcreator-mcp           # serve over stdio
uv run pytest                    # 78 tests, builds its own temp index
```

For a single shared server instead of per-machine installs, run
`uv run testcreator-mcp --transport http --host 0.0.0.0 --port 8000` and point clients at
`http://<host>:8000/mcp` (unauthenticated — trusted networks only).

The root `.mcp.json` already points hosts at this server, so no per-machine configuration is
needed. See `docs/SHARING.md` for host-specific setup and `docs/TOOL_REFERENCE.md` for the tool
surface.

### Job Tracker (`006_JobTrackerAI`)

```bash
cd 006_JobTrackerAI
npm install
npm run dev       # http://localhost:5173
npm run build     # production bundle in dist/
npm run lint      # oxlint
```

> If `NODE_ENV=production` is exported in your shell, npm skips dev dependencies — install with
> `npm install --include=dev`, and note that Vite will run without fast refresh.

All data stays in the browser (IndexedDB, per origin). Use the in-app **Export** to move a board
between machines.

## Shared configuration

- **`.mcp.json`** — stdio server registration consumed by Command Code, Claude Code, Cursor,
  Copilot, and VS Code, so one file covers every host.
- **`.commandcode/settings.json`** — agent permission rules.
- **`.commandcode/skills/testplan-create/`** — an Agent Skill in the cross-agent `SKILL.md`
  format, with `references/` (checklists, templates) and `assets/`.
- **`.commandcode/taste/taste.md`** — preferences learned from working sessions, kept in version
  control deliberately so they travel with the repo.
- **`16_AI_Agent_CrewAI/.commandcode/`** — the same settings/taste pair scoped to that project.

## Conventions

- One numbered folder per topic (`NNN_Topic`) at the repository root; the numbering reflects the
  order the topics were picked up rather than an enforced sequence.
- Runnable projects carry their own `README.md` with setup, usage, and design notes; documentation-only
  topics keep their material in place.
- Agent configuration is committed alongside the code rather than gitignored.
- Credentials are local-only: `JIRA_Details.txt` (Jira URL, email, API token) and any `.env` stay
  untracked and gitignored. Nothing in the repo should carry a token — prompts and specs reference
  where a key comes from, never the key itself.
