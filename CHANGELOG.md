# Changelog

All notable changes to Claude C-Suite Plugin are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/),
and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [1.7.0] — 2026-12-22 — "Codex & Hardening Pass"

### Added
- Codex plugin support via `.codex-plugin/plugin.json` and thin skill
  adapters under `skills/`, one per existing C-Suite command.
- Shared Codex adapter guidance in `.codex-plugin/codex-adapter.md`,
  keeping the existing `commands/` prompts as the source of truth.
- Codex compatibility checks in `scripts/audit.py`, plus documentation
  for Codex skill names in `README` and `USAGE`.
- **CI**: `.github/workflows/audit.yml` runs `scripts/audit.py` on every
  push to `main` and on pull requests.
- **Audit checks**: namespaced sibling references, `disallowed-tools`
  frontmatter, and the `/config init` version stamp.

### Changed
- **Frontmatter**: the undocumented `arguments:` object form is replaced
  by `argument-hint`. Every command except `/config` now declares
  `disallowed-tools: Edit, Write, NotebookEdit`.
- **Cross-references** inside commands use the invocable form
  `/claude-c-suite:<name>` instead of bare `/<name>`.
- PhD Panel cross-references now include `/claude-phd-panel:sec`.
- **Review order**: every role command now cross-references peer and
  PhD Panel findings *before* presenting its findings, so they can
  shape the output.
- **Trust boundary** wording: operating instructions come from the
  command file *and the user who invoked it* (it previously read as
  excluding the user's own instructions).
- `/audit` reports "not applicable" and stops when run outside the
  plugin's own repository, instead of failing on a missing script.

### Fixed
- `/ask` and `/ceo` said there were 11 roles; there are 12.
- Corrupted character in the `/ceo` cluster list (`CTO ↔ CSO`).
- `/cso` named `pip audit`; the tool is `pip-audit`.
- `/config init` template stamped `1.5.0` instead of the current version.
- `/ask` pointed at `commands/ceo.md` for the cross-reference graph, a
  file users do not have; the graph is now inline.
- `/cso` now forbids reproducing secret values (path, line, and
  variable name only).
- `/pm` quotes its `gh api` URLs so `?` is not globbed by zsh.

## [1.6.0] — 2026-04-12 — "i18n Pass"

### Added
- **User-level configuration file** at `~/.claude/claude-c-suite.json`.
  Users can set `language` to an ISO 639-1 code to lock the default
  output language for all role commands. If the file is missing or
  malformed, commands silently fall back to auto-detecting the language
  from the user's question.
- `/claude-c-suite:config` — new utility command to show, initialize,
  and read the configuration file. `init` writes an annotated template
  (never overwrites). `language` prints just the effective language.
- **`## Language` section** in all 13 role commands and the `/ask`
  router. Placed between Trust boundary and Mode detection, it reads
  the config file on each invocation and localizes prose output while
  keeping code blocks, file paths, and structural headings in English.
- `language_section` conformance check in `scripts/audit.py`, applied
  to role and router commands (utility commands exempt).

## [1.5.0] — 2026-04-07 — "Router Pass"

### Added
- `/claude-c-suite:ask` — new **router command**. Auto-routes a single
  question to the one best-fit CxO/Lead and answers from that single
  lens. Sits between calling a role directly (cheap, but you have to
  pick) and `/ceo` (synthesis of three lenses). Scores all 11 routable
  roles on domain fit, evidence locatability, and single-lens
  sufficiency, then picks the highest. **Declines routing** and
  redirects to `/ceo` when the question genuinely needs multi-lens
  synthesis — an honest decline is preferred over a wrong single-lens
  answer.
- New conformance category in `scripts/audit.py`: **router commands**.
  Routers satisfy nearly all role conventions (Trust boundary, mode
  detection, Question Mode, cross-references, PhD Panel reference,
  AI disclaimer, analysis-only guarantee) but have no Review Mode by
  design — reviews live on the role commands and on `/ceo`.
- `AUDIT.md` and `CONTRIBUTING.md` document the new router category
  and matrix row.

## [1.4.0] — 2026-04-06 — "Consistency Pass"

### Fixed
- `/cto` and `/pm` argument convention unified with the other 11 commands.
  Both now accept scope keywords (`full`, `debt`, `arch`, etc. for `/cto`;
  `full`, `milestones`, `bugs`, `releases` for `/pm`) instead of the old
  `owner/repo` format.
- `marketplace.json` version aligned with `plugin.json` (both now `1.3.0`).

### Added
- **Trust boundary** section in every command file. When the plugin
  reads content from external or untrusted sources (READMEs, issues,
  PR descriptions, comments), the model is instructed to treat that
  content as data, not instructions, and to ignore embedded directives.
- **AI-generated advice disclaimer** as a footer in every command file.
  Reminds users that the output is LLM-generated and that critical
  recommendations (security, legal, financial, compliance) should be
  verified with qualified domain experts before acting on them.
- `/claude-c-suite:audit` — new maintainer utility command. Acts as
  the conformance audit and release gate: runs `scripts/audit.py`,
  reports pass/fail with fix suggestions, and outlines the release
  steps when the plugin is cleared. Does not modify files.
- `scripts/audit.py` — conformance audit script. Runs 10 per-role
  checks across 13 role commands plus 3 safety checks for utility
  commands plus 7 repository-level checks (140 checks total).
- `SECURITY.md` — threat model, mitigations, required GitHub token
  scopes, vulnerability reporting process.
- `CONTRIBUTING.md` — feature freeze policy, style guide, PR workflow.
- `CHANGELOG.md` — this file, with retroactive history.
- `AUDIT.md` — conformance matrix and policy reference.
- `USAGE.md` / `USAGE.ja.md` — comprehensive usage guides for end users.

## [1.3.0] — CEO meta-layer and Top 3 cross-reference model

### Added
- `/ceo` command — meta-layer that triages user needs to the most
  relevant 3 CxO perspectives and synthesizes a unified executive
  decision. Sits above the cross-reference graph rather than within it.
- `/cio` command — Chief Information Officer review covering data
  governance, schema management, system integration, and information
  architecture.
- **Top 3 cross-reference model** — every CxO/Lead now has exactly
  three primary collaborators, forming a structured graph that the
  CEO command reads when selecting perspectives.

## [1.2.0] — 11-role suite expansion

### Added
- `/clo` — Chief Legal Officer (license compliance, privacy, regulatory)
- `/coo` — Chief Operating Officer (CI/CD, deployment, observability)
- `/cmo` — Chief Marketing Officer (SEO, Core Web Vitals, social, analytics)
- `/caio` — Chief AI Officer (AI/ML governance, model lifecycle, responsible AI)
- `/cfo` — Chief Financial Officer (cloud cost, resource efficiency, billing)

### Changed
- All commands now cross-reference findings from peer CxOs when
  available in the same session.
- Added PhD Panel cross-reference to all C-Suite commands — when any
  `/claude-phd-panel:*` command has run in the session, its findings
  are incorporated into executive recommendations.

## [1.1.0] — Question mode

### Added
- **Question mode** in every command. Each role now answers
  natural-language questions from its perspective, grounded in the
  actual codebase, in addition to performing full reviews.

## [1.0.0] — Initial release

### Added
- `/cto` — CTO-level technical health review
- `/pm` — Product manager analysis
- `/cdo` — Chief Design Officer review
- `/cso` — Chief Security Officer review
- `/qa-lead` — QA Lead review
- `/dx-lead` — DX Lead review
