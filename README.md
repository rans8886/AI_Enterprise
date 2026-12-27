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
| [`003_Local_TC_Generator`](./003_Local_TC_Generator) | **Local TC Generator** — two-screen Streamlit app that turns a Jira ticket ID into test-case drafts. Credentials and provider live in a Settings screen; generation runs on local Ollama (`gemma3:1b`) with Groq as fallback; output follows the markdown template in `templates/`. Includes the original brief, the RICE POT rewrite, and a Streamlit implementation under `src/`. | Runnable |
| [`005_MCP_Create_Vibe`](./005_MCP_Create_Vibe) | **TestCreator MCP** — a shareable [FastMCP](https://gofastmcp.com) server that turns 5,000 VWO test cases into a grounded, queryable library, with guard-railed tooling for authoring new cases in the same house style. | Runnable |
| [`005_JobTrackerAI`](./005_JobTrackerAI) | **Job Tracker** — a local-first Kanban board for job applications. React + Vite + Tailwind, all data in IndexedDB, no backend. | Runnable |
| [`007_AI_Agents`](./007_AI_Agents) | Agent prompt library and the **Jira Test Plan Creator** built with **B.L.A.S.T.** (Blueprint, Link, Architect, Stylize, Trigger). The Streamlit app runs a three-layer pipeline: parse a Jira ID → fetch the ticket → build a prompt → generate a validated JSON test plan with Groq (`openai/gpt-oss-20b`) → render Markdown/JSON downloads. Includes B.L.A.S.T. docs, SOPs, tools, tests/verification notes, and `ARCHITECTURE.md`. | Runnable |
| [`09_LangFlow`](./09_LangFlow) | **LangFlow** — visual builder for LLM flows and agents, run locally in a Python 3.11 venv with the Groq provider bundle (`lfx-bundles[groq]`) installed. Ships an exported flow (`Chat Input → Groq → Chat Output`) and install/run notes. | Runnable |
| [`013_MCP_Basics`](./013_MCP_Basics) | MCP fundamentals: the host / client / server split, and the tools (actions) vs. resources (read-only) vs. prompts (reusable recipes) model. | Notes |
| [`SKILL`](./SKILL) | Agent Skills research: where `SKILL.md` packages are discovered by each coding agent (Claude Code, Cursor, Copilot, Kiro, OpenCode, …) and why `.agents/skills` is the portable choice. | Notes |
| [`16_AI_Agent_CrewAI`](./16_AI_Agent_CrewAI) | CrewAI architecture: how a **crew** coordinates **tasks** carried out by **agents**, and how the parts map to Python. Covers the agent (`role`, `goal`, `backstory`, `tools`, `llm`), the task (`description`, `expected_output`, `context`), the crew and its sequential vs. hierarchical process, and an end-to-end requirements → draft → review → proposed-test-cases sketch. | Notes (diagrams) |

## Repository structure

```text
AI_Enterprise/
├── .gitignore                            # venvs, caches, temp artifacts, local credentials
├── .mcp.json                             # MCP server registrations shared by every host
├── .commandcode/                         # Command Code agent configuration
│   ├── settings.json                     # permissions
│   ├── design/                           # shared design-system docs for UI projects
│   │   ├── design-system.md              # token spec (colors, type, components, motion)
│   │   └── design-system.html            # visual token preview
│   ├── skills/
│   │   └── testplan-create/              # Agent Skill (SKILL.md + references/assets)
│   └── taste/                            # coding preferences learned from sessions
│
├── 001_LLM_BASIC/
│   └── ANTI-HALLUCINATION.rules.md
├── 002_Prompt_Engineering/
│   └── RICE POT Prompt.md
├── 003_Local_TC_Generator/               # Local TC Generator — Streamlit app + prompts
│   ├── src/
│   │   ├── app.py                        # chat screen: Jira key -> prompt -> LLM -> output
│   │   ├── pages/settings.py             # credentials + provider settings + test buttons
│   │   ├── config_store.py               # .env seeding + config.json persistence
│   │   ├── jira_client.py                # Jira REST fetch + acceptance-criteria extraction
│   │   ├── llm_client.py                 # Ollama local model + Groq fallback
│   │   ├── requirements.txt
│   │   ├── Prompt.md                     # original build brief (verbatim)
│   │   ├── Finetune_Prompt.md            # same brief rewritten as RICE POT
│   │   ├── plan.md                       # implementation plan
│   │   └── Application_Screenshot.jpg
│   └── templates/
│       └── testcase_creator.md           # strict markdown table the LLM must fill
├── 007_AI_Agents/
│   └── Test-Plan-Agent-BLAST/            # Jira Test Plan Creator — Python / Streamlit
│       ├── BLAST.md                      # B.L.A.S.T. master system prompt
│       ├── Prompt_Used.md                # kickoff prompt: Jira ID -> test plan
│       ├── ARCHITECTURE.md               # whole-system architecture overview
│       ├── README.md                     # setup, run, folder map
│       ├── task_plan.md                  # phases, goals, checklists, gates, DoD
│       ├── findings.md                   # Jira API findings, curl examples, constraints
│       ├── progress.md                   # timestamped execution log
│       ├── LLM.md                        # Project Constitution: schemas, rules, invariants
│       ├── architecture/                 # Layer 1 SOPs
│       │   ├── 01_jira_fetch_sop.md
│       │   ├── 02_test_plan_generation_sop.md
│       │   └── 03_ui_delivery_sop.md
│       ├── tools/                        # Layer 3 deterministic tools
│       │   ├── errors.py
│       │   ├── fetch_ticket.py
│       │   ├── build_prompt.py
│       │   ├── llm_client.py
│       │   └── render_plan.py
│       ├── templates/test_plan_template.md
│       ├── orchestrator.py               # Layer 2 navigation / orchestration
│       ├── config_store.py               # .env loader + config.json persistence
│       ├── app.py                        # Streamlit UI
│       ├── assets/styles.css             # UI tokens + component styles
│       ├── .streamlit/config.toml        # Streamlit theme tokens
│       ├── requirements.txt
│       └── .env.example                  # placeholder keys only
├── 09_LangFlow/                          # LangFlow — visual LLM flow builder
│   ├── Notes.md                          # install + run notes
│   ├── AIAgents/
│   │   └── First_LangFlow_Agent.json     # exported flow: Chat Input -> Groq -> Chat Output
│   └── .venv/                            # gitignored (langflow + lfx-bundles)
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
├── 005_JobTrackerAI/                     # Job Tracker — React / Vite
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

Local-only files stay gitignored: `.env` (everywhere), `config.json`, `.tmp/`, `__pycache__/`,
`.venv/` / `venv/`, `node_modules/`, `dist/`, `data/*.db`, and `JIRA_Details.txt`.
The corpus CSV is committed.

## Running the projects

### Jira Test Plan Creator (`007_AI_Agents/Test-Plan-Agent-BLAST`)

```powershell
cd 007_AI_Agents\Test-Plan-Agent-BLAST
py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env        # then fill in Jira + Groq values
.venv\Scripts\python.exe -m streamlit run app.py   # http://localhost:8501
```

Required `.env` keys: `JIRA_URL`, `JIRA_EMAIL`, `JIRA_API_TOKEN`, `GROQ_API_KEY`,
`GROQ_MODEL` (default `openai/gpt-oss-20b`). Sidebar settings save to local `config.json`.
Ask: `create a test plan for KAN-3`. See `ARCHITECTURE.md` for the three-layer flow, schemas,
and extension guide.

### Local TC Generator (`003_Local_TC_Generator`)

```powershell
cd 003_Local_TC_Generator
py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install -r src\requirements.txt
# create src\.env with JIRA_URL, JIRA_EMAIL, JIRA_API_TOKEN, GROQ_API_KEY, OLLAMA_URL, OLLAMA_MODEL
cd src
..\.venv\Scripts\python.exe -m streamlit run app.py   # http://localhost:8501
```

Generation defaults to local Ollama (`gemma3:1b`, `http://localhost:11434`) with Groq fallback
when configured. Provider and credentials can be updated from the Settings page.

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

### LangFlow (`09_LangFlow`)

```powershell
cd 09_LangFlow
uv venv .venv --python 3.11
uv pip install langflow --python .venv\Scripts\python.exe
uv pip install "lfx-bundles[groq]==1.3.21" --python .venv\Scripts\python.exe   # Groq provider bundle
$env:LANGFLOW_SUPERUSER="admin"; $env:LANGFLOW_SUPERUSER_PASSWORD="<local password>"
.venv\Scripts\langflow.exe run --host 127.0.0.1 --port 7860   # http://localhost:7860
```

LangFlow 1.14 requires `LANGFLOW_SUPERUSER` / `LANGFLOW_SUPERUSER_PASSWORD` at startup (the login
credentials for the UI). Groq components ship in the `lfx-bundles` metapackage; pin `1.3.21` to match
LangFlow 1.14.1's `lfx` (`1.4.x` requires `lfx>=1.15`). Never commit the Groq API key — set it in the
LangFlow UI (Global Variables / node field) or via the `GROQ_API_KEY` environment variable.

### Job Tracker (`005_JobTrackerAI`)

```bash
cd 005_JobTrackerAI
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
- **`.commandcode/design/`** — design-system token spec and visual preview for the UI projects.
- **`.commandcode/taste/taste.md`** — preferences learned from working sessions, kept in version
  control deliberately so they travel with the repo.
- **`16_AI_Agent_CrewAI/.commandcode/`** — the same settings/taste pair scoped to that project.

## Conventions

- One numbered folder per topic (`NNN_Topic`) at the repository root; the numbering reflects the
  order the topics were picked up rather than an enforced sequence.
- Runnable projects carry their own `README.md` with setup, usage, and design notes; documentation-only
  topics keep their material in place.
- Agent configuration is committed alongside the code rather than gitignored.
- Credentials are local-only: `JIRA_Details.txt` (Jira URL, email, API token), `.env` files, runtime
  `config.json`, and `.tmp/` artifacts stay untracked and gitignored. Nothing in the repo should
  carry a token — prompts and docs reference where a key comes from, never the key itself.
