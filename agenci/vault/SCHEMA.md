# SCHEMA.md — Vault Operational Contract

This document is the contract Claude reads at the start of every vault workflow. It defines how to think, write, name, and log. If this contract conflicts with anything else, follow this contract. If something is ambiguous, ask the user.

## 1. Purpose

This vault is the user's business and personal knowledge layer. It implements Andrej Karpathy's [LLM Wiki pattern](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f): raw sources are preserved immutably in `system/sources/`, the wiki is a compiled artifact under `business/` and `personal/`, and this file is the schema. Audiences are Claude (operational reader at every workflow) and the user (human reader via Obsidian).

## 2. Three-layer model

Following Karpathy: (a) **raw sources** — the immutable archive in `system/sources/YYYY/MM/`. Inputs are preserved forever. (b) **the wiki** — compiled markdown pages in `business/` and `personal/`, cross-linked with `[[wikilinks]]`, kept current by Claude. (c) **the schema** — this file. The wiki "is compiled once and then kept current, not re-derived on every query" (Karpathy). Maintenance burden is the LLM's, not the user's.

## 3. Workflows

This vault has 4 operational primitives. Three are explicit slash commands; the fourth is informal.

### 3.1 Ingest — `/vault-ingest`

The single canonical compile step from inbox to wiki.

**Pre-checks**
1. Read this file (`vault/SCHEMA.md`) to refresh context.
2. List `vault/system/inbox/`. If empty, stop with "inbox is empty — nothing to ingest."

**One table, one OK:**
3. Read every inbox file. Text and PDFs via the Read tool. Images via Claude's vision. Audio files (`.mp3`/`.wav`/`.m4a`) are flagged and skipped — Claude cannot transcribe inline.
4. **Propose one table** for the whole inbox: file → target page (path, slug), merges of notes on the same topic, and which files stay (living project notes that memory or project files point to). One OK from the user approves the whole table.
5. **Ask separately only** when a file would change the content of an existing page (adding a `related:` link does not count): show what changes.

Why: captures are written in chat with the user and already carry the decision + why, so discussing each file again repeated work. Karpathy prefers one-at-a-time for himself but allows batch ingest.

**Per approved file (page by page):**
6. Write or update wiki pages with frontmatter per Section 5.
7. Cross-link from related pages where appropriate. Claude scans `index.md` + nearest-topic pages to find link targets.
8. Move source: `vault/system/inbox/<file>` → `vault/system/sources/YYYY/MM/<file>`.
9. Append `log.md` entry per Section 8 format with `ingest` event type.
10. Update `index.md` — add new entry or refresh existing one-line summary.

**After all inbox files processed:**
11. Auto-lint touched pages per Section 3.3. Report findings.
12. Summary message: `Processed N inbox files. Wrote M new pages, touched K existing. Lint: <findings or "clean">.`
13. Run backup via `agenci/backup/backup.ps1` (never use git in the vault).

**Edge cases:**
- **Audio source** → skip with message `<file> is audio — transcribe first (drop transcript .md into inbox) and re-run.`
- **Empty / malformed file** → skip with message; do NOT move to `system/sources/`. User decides.
- **Cross-file themes** → if 2+ inbox files share a theme, propose the merge or synthesis page in the step-4 table.
- **User cancels mid-ingest** → any already-written changes stay on disk; restore from the latest `agenci/backup/backup.ps1` backup if needed (never use git in the vault).

### 3.2 Capture — `/capture <text>` or phrase trigger

Mid-chat assisted inbox-write. Writes a file to `vault/system/inbox/`; the wiki update waits for the next `/vault-ingest`. **Never writes directly to the wiki.** Captures are **thin** — decision + why only, never code (§4.1).

**Trigger** — any of:
- Verbatim phrase: `capture this:`, `capture:`, `vault this:`, `vault:`, or `obsidian:` at the start of a sentence. Content is everything after the trigger.
- Slash command: `/capture <text>`. Content is the argument.
- A plain request to save something to the vault or its inbox (e.g. "save this to the vault", "zapisz to w vaulcie"). Content is what the request points at.
- Proactive offer is OFF by default. Claude does not spontaneously suggest captures.

**The request is the go-ahead.** When the user asked for the capture, Claude does not ask "OK?" before writing: a second confirmation of an explicit request is redundant. Claude asks only when the request leaves unclear what to capture or where it belongs.

**Per capture:**
1. Parse the trigger and content.
2. Pick a slug + brief session-context yourself.
3. Write `vault/system/inbox/YYYY-MM-DD-<slug>.md`:
   ```
   ---
   type: capture
   origin: chat
   captured: YYYY-MM-DDTHH:MMZ
   session-context: <brief — e.g., "example-topic">
   ---

   ## Verbatim
   > <user's exact words>

   ## Surrounding context (1–2 lines)
   <brief context for the ingest pass to draw on later>
   ```
4. Append an entry to `log.md` per Section 8 with `capture` event type and `wrote:` pointing at the new inbox file (`system/inbox/YYYY-MM-DD-<slug>.md`). The next `/vault-ingest` updates `wrote:` to the final wiki page path when it processes this capture file.
5. Run backup via `agenci/backup/backup.ps1` (never use git in the vault).
6. Tell the user the path written, then return to the prior conversation.

**Edge cases:**
- **Empty capture** (`capture this:` with nothing after) → ask "capture what?"
- **Slug collision** (same date + slug already exists) → append `-2`, `-3`, etc.
- **Mid-task capture** → write only `vault/system/inbox/<file>` and `vault/log.md`; other in-progress work is not affected.
- **Non-vault session** → refuse with: "this Claude Code session is in `<cwd>`, not the vault root — start a session where `vault/SCHEMA.md` lives to capture."

### 3.3 Lint — `/vault-lint`

Health check. Manual full-vault sweep, OR auto-run on touched pages after each `/vault-ingest`.

| Check | What it does |
|---|---|
| **Orphan** | Pages not linked from `index.md` AND no incoming wikilinks → flag, ask user. |
| **Broken wikilink** | `[[foo]]` pointing to non-existent file → flag, propose rename or remove. |
| **Frontmatter** | Missing `title`, `type`, `created`, or `updated` → flag, propose autofix. |
| **Stale** | `updated` >90 days AND no `log.md` activity referencing the page → flag for review. NEVER auto-delete. |
| **Duplicate slug** | Same slug under two folders → flag, ask which is canonical. |
| **Contradiction** | Flag pages with directly-negated present-tense claims (e.g., "Feature X is disabled" vs "Feature X is enabled"). Low precision; skip when not confident; flags for human review only. |
| **Index coverage** | Every wiki page has exactly one entry in `index.md` → flag missing/duplicate. |

Findings go to `vault/.lint-report.md`. Autofixes that Claude proposes are applied during the next `/vault-ingest` pass (backed up via `agenci/backup/backup.ps1`).

### 3.4 Query — informal

No dedicated slash command. When the user asks "what does the vault say about X?" in any Claude Code session in this vault, Claude reads `index.md`, follows wikilinks to relevant pages, synthesizes an answer with citations to the wiki paths. Useful answers can be filed back to the wiki via the standard capture → ingest flow.

### 3.5 Calendar backup — direct-write exception

Dates (publications, dated tasks) live in the user's Google Calendar as the source of truth. The vault keeps a backup; decisions, rules, and notes stay in the vault.

- **Scope:** only `system/kalendarz-google-backup.md` (daily copy of the Google Calendar, overwritten in place).
- **Who:** the scheduled task `sync-kalendarz` (read-only in Google).
- **No `log.md` / `index.md` entries** for exports. The file is its own record.
- **Backup** via `agenci/backup/backup.ps1` after each export.

## 4. Inbox protocol

1. **Valid items:** markdown files, PDFs, plain text, transcripts, screenshots / images. Audio files (`.mp3`, `.wav`, `.m4a`) are flagged and skipped — transcribe externally and drop the transcript `.md` instead.
2. **Naming:** capture files use `YYYY-MM-DD-<slug>.md`. Standalone files keep their original names.
3. **Inbox is a queue, not storage.** Files don't stay there after ingest.
4. **Move on ingest:** `/vault-ingest` moves processed files to `system/sources/YYYY/MM/<original-filename>` as part of the same pass that writes the wiki page.
5. **Empty inbox:** `.gitkeep` is preserved to keep the empty folder present.

### 4.1 The thin-capture rule — decision + why, not code

The vault holds **product/user decisions and the WHY behind them — not code.** A capture (whether via `/capture` or a file dropped directly into `system/inbox/` during a `/goal` session) carries ONLY:

- the user ask / the decision,
- the fork considered + the option chosen,
- the **why** — the reasoning that is NOT recoverable from code,
- at most a one-line pointer to where it shipped (PR #, branch).

It must **NOT** carry: `file:line` refs, commit hashes, test counts, deploy version ids, device-verification logs, schema/migration mechanics, or multi-step "port notes" / implementation handoffs. Those go in the **PR description** (handoff + what shipped), **`docs/workflows/*.md`** (how the flow works today), **`docs/STATE.md`** (current deploy / gate / branch / device / cred state), or a scratch file — never the vault. A fat decision-log forces the ingest pass to do heavy distillation and lets the queue silt up.

**Division of labour** — so the same "why" isn't written four times:

| Layer | holds |
|---|---|
| code + git | what it does, the mechanics, the history (`file:line`, commits, tests) |
| `docs/workflows/*.md` | how each flow works *today* — operational why, for the implementer |
| `vault/` | the distilled **product/user why** — the fork chosen + the philosophy, the narrow durable slice |
| `CLAUDE.md` | a terse orientation map → pointers into docs + vault, not a decision changelog |
| `docs/STATE.md` | this-repo **fast-changing working-state** — what's deployed where, what's in flight, installed builds, dev test accounts (present-tense; travels with the branch) |

**One home per decision — the rule that stops the duplication.** A decision's *reasoning* lives in exactly ONE place; every other mention is a `[[wikilink]]` or a one-line pointer, never a second copy of the why. Which place, by the kind of decision:

- a **cross-cutting principle / law** (spans screens or subsystems) → a `vault/business/<project>/` page everything else links to;
- a **subsystem's product / design why** → that subsystem's `vault/business/<project>/` page;
- **why the code is written a specific way** (a gotcha that only makes sense at the code) → a **code comment on that line** — it travels with the code and is found when you next touch it.

`docs/workflows/*.md` owns the **how** and *links* to the why; its decision index is one-line-plus-link, not the reasoning. (Workflow docs written before this rule that still carry full decision-logs are grandfathered — migrating their why into vault is a separate, deliberate pass.)

This is not a demand for *zero* overlap — a one-line "why" echoed in a code comment and the vault is fine. The rule is: the vault gets the distilled product-why and nothing bulky; operational detail stays in `docs/workflows`; code/deploy mechanics stay in git.

**Cadence.** Run `/vault-ingest` at the end of each `/goal` session (thin files ingest in seconds) so the inbox stays a queue, not an archive (§4 item 3).

## 5. Wiki page conventions

### 5.1 Frontmatter (universal required)

Every wiki page (and capture inbox file) carries:

```
---
title: <human-readable title>
type: principle | decision | input | entity | daily | capture | concept
created: YYYY-MM-DD
updated: YYYY-MM-DD
---
```

Optional but commonly useful:
- `sources:` — array of explicit paths to `system/sources/...` files OR `log.md#<anchor>` entries
- `tags:` — array of free-form kebab-case tags
- `related:` — array of `[[wikilinks]]` to related pages
- `domain:` — `business | personal`; mirrors the page's top-level folder (Section 10).
- `expose:` — `never` to withhold a page from any future external exposure (Obsidian Publish, MCP server) regardless of folder (e.g. the secrets-rotation runbook). Absent = follows the page's folder gating (Section 10).

### 5.2 Frontmatter per type

Codified as patterns emerge during ingest. Seed:

- `decision` → `status: active | superseded | reversed`, optional `alternatives:`
- `input` → `source-title`, `source-author`, `source-url`
- `daily` → `date:` (matches filename)
- `entity` → `entity-type: person | company | competitor | tool`, `aliases:`

**Product-build types.** An in-flight product whose working files are themselves the deliverable keeps them as LIVING pages rather than distilling them into a decision record — the drafts and the unfilled voice slots ARE the work. Those pages carry `status: draft | review | shipped` plus:

- `spec` → the master design doc for a product (one per product; everything else links to it)
- `artifact` → the shippable thing itself (a prompt, a template, a file the buyer receives)
- `working-draft` → raw material being edited down into a deliverable; may carry `🗣️` voice slots
- `draft` → prose being written for the deliverable

> **Boundary — this is not a licence to fatten the vault (§4.1).** Living product pages are the exception
> for a *product whose source files are the artifact*, not for engineering work-in-progress. Code
> mechanics, deploy state and implementation handoffs still never come here.

Append to this list when a new type stabilizes.

### 5.3 Naming

- Slugs are kebab-case, ASCII only, no diacritics (MCP-friendly).
- Date prefix `YYYY-MM-DD-` for time-ordered content: decisions, captures, daily notes.
- No date prefix for stable identifiers: entity, concept, principle pages.
- Pluralized folder names when spawned: `decisions/`, `principles/`, `entities/` — never singular.

### 5.4 Cross-linking

Use `[[wikilinks]]` in wiki page bodies. Obsidian renders them and broken-link detection is automatic.

Use explicit relative paths (`business/projekty/example-project/principles/foo.md`) in `log.md` entries and in frontmatter `sources:` fields (e.g., when pointing at PDFs or other non-markdown archives in `system/sources/`). Machine-parseable; MCP-friendly.

## 6. Folder-spawn rules

- **Reuse first.** If a new page fits an existing folder, use it. Don't multiply categories.
- **Spawn threshold.** Only create a new folder when 3+ pages share a coherent type that doesn't fit existing folders. Below 3, keep pages at the parent level with `type:` frontmatter doing the categorizing.
- **SCHEMA update.** Every new folder spawned triggers a one-line addition to Section 6.1 below capturing the folder's purpose.

### 6.1 Known folders

- `system/` — non-wiki, machine-managed vault plumbing (kept separate so the vault root shows only content folders).
- `system/zasady-agentow.md`, `system/zasady-ogolne.md`, `system/delegacja.md` — rule files loaded by `CLAUDE.md`; edited in place (no inbox), then a `log.md` entry and a backup.
- `system/inbox/` — the ingest queue (§3.1, §4); raw files awaiting compile, not wiki pages.
- `system/sources/` — the immutable raw-source archive (`system/sources/YYYY/MM/`, §2); preserved forever, not wiki pages.
- `business/` — everything meant to earn money: projects, products, business ideas, and channels.
- `business/projekty/` — project pages and finished-project history entries.
- `business/social-media/` — content, channels, and social media workflows.
- `personal/` — the user's private life: mindset, daily notes, and personal reference.

_(Appended to as folders spawn during real ingests.)_

## 7. index.md format

```markdown
# Index

## business/projekty
- [[example-principle]] — Core principle guiding project decisions

## business/social-media
- [[2026-01-05-example-decision]] — Decision on content publishing cadence

## personal
- [[personal/example-note|example-note]] — Example personal reference note

## personal/daily
- [[2026-01-05]] — Daily note
```

- One section per folder (or sub-folder if it has its own pages).
- One line per page: `- [[wikilink]] — one-line summary`.
- Updated on every `/vault-ingest` and `/capture`.

## 8. log.md format

```markdown
## [2026-01-05] ingest | Example source — core principle
- source: system/sources/2026/01/example-source.pdf
- wrote: business/projekty/example-principle.md
- touched: index.md, business/projekty/overview.md

## [2026-01-05] capture | przykładowa decyzja
- source: chat (Claude Code session)
- wrote: system/inbox/2026-01-05-przykladowa-decyzja.md
```

- Event types: `ingest` (inbox file → wiki page), `capture` (thought in chat → inbox file), `move` (page relocated within the wiki, e.g. a folder spawn — record `from:`/`to:`/`reason:`), `skip` (inbox item consciously not ingested — record `source:`/`reason:`, with no `wrote:`), `remove` (a compiled wiki page retired from the wiki — record `from:`/`reason:`, optional `de-linked:`; the immutable `system/sources/` original is retained per §2 unless explicitly purged).
- Append-only at the entry level — new entries are added at the bottom; existing entries are NEVER deleted or reordered. The only permitted in-place edit is `/vault-ingest` updating the `wrote:` field of a capture entry from the inbox path to the final wiki path.
- Entries are anchored by the `## [date] event | title` line so external tools can grep.
- `wrote:` on capture entries initially points at the inbox file; the next `/vault-ingest` updates it to the final wiki page path when the capture is processed.

## 9. Personal subtree conventions

**Daily notes** live at `personal/daily/YYYY/MM/YYYY-MM-DD.md` (year/month nested, scales to years). Frontmatter `type: daily`, `date: YYYY-MM-DD` (matches filename).

**Cross-refs into project content.** Personal pages can wikilink to project pages (e.g., `[[example-principle]]` in a daily note). The reverse is also fine — a project page can link to a personal page when the personal context sources a principle.

**Privacy posture.** Private content stays inside the vault and does not leave the vault (backed up via `agenci/backup/backup.ps1`, never use git in the vault). If the vault is ever exposed externally (Obsidian Publish, MCP server with auth), the `personal/` subtree gates differently — see Section 10.

## 10. Two areas: business and personal

The wiki has **two top-level folders side by side**: `business/` and `personal/`. Rule for grey cases: if it is meant to earn money → `business/`; if it is about the user's life → `personal/`. A page filed on the "wrong" side is harmless: search and `[[wikilinks]]` work by name, not folder. The `domain:` frontmatter field (Section 5.1) mirrors the top-level folder.

**Never-expose pages.** Some pages must be withheld from any future external exposure (Obsidian Publish, MCP server) regardless of which folder they sit in, flagged with `expose: never` frontmatter (Section 5.1). Example: `business/projekty/api-keys-rotation.md` — a value-free runbook that still maps *where* secrets live. The `personal/` subtree as a whole also gates differently on external exposure (Section 9).

---

_This contract evolves with the vault. Update it when patterns stabilize, not before they emerge._
