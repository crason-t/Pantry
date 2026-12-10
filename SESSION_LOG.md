# Pantry — Session Log

## Current State (as of 2026-12-09)

- **Master:** includes #56 (ingestion instructions), #57 (capsule SANDBOX
  label) and #58 (step titles, migration `a3c9e1f4b2d7`), all merged
  straight to master without PRs at Carson's request.
- **Board:** PANTRY-31 and PANTRY-32 done.
- **Open PR from another session:** #55 (JSON-LD quantity/unit split,
  branch `worktree-pantry-8-jsonld-qty`). It touches `pipeline.py`, which
  #56 also changed, so it needs a small conflict fix before merging.
- **Main checkout on Carson's Mac** is on `master`. A stash
  (`pre-sync copy of #56/#57 work`) holds the pre-merge uncommitted copy;
  it's redundant and safe to drop.
- **Running locally:** Pantry dev (5173/8000), ticket board (5180/8010),
  capsule-2 (5102/8102) serving the main checkout. Launchers in
  `.pantry-env/` (gitignored): `start-pantry.command`,
  `start-ticket-tracker.command`, `capsule-2-up.command`,
  `migrate-dev-and-capsule-2.command`.
- **Dev machine is now Carson's Mac** (`~/Claude/Projects/Pantry`); the
  frontend is Vite + React on 5173.
- Untracked by design in main checkout: `docs/Carson's Notes.md`,
  `Pantry/` (Obsidian vault), `scripts/run-pantry.sh` (Carson's local
  launcher, not yet committed).
- All five `.claude/worktrees/*` entries plus
  `pantry-worktrees/recipe-customization` show as prunable (#47).

---

## History

### 2026-12-09 (PANTRY-31 ingestion instructions, capsule SANDBOX label, PANTRY-32 step titles)
**Did:**
- #56 / PANTRY-31: optional Instructions field on the ingest page
  (`frontend/src/pages/IngestPage.tsx`) → `instructions` on `POST
  /recipes/ingest` (`backend/app/api/routes/recipes.py`) → passed to the
  extraction prompt via `build_extraction_prompt`
  (`backend/app/services/ingestion/claude_extractor.py`). URLs with
  instructions skip JSON-LD (`pipeline.py`). New tests in
  `tests/test_ingestion_pipeline.py` and `tests/test_claude_extractor.py`.
  Verified against Cookwell's spicy lamb meatball bowl with "Only the lamb
  meatballs": 7 meatball ingredients and 4 meatball-only steps.
- #57: large "SANDBOX" label top-left in capsule envs
  (`SandboxLabel` in `frontend/src/components/EnvBadge.tsx`).
- Brought up the dev stack, ticket board and capsule-2 on the Mac via
  double-click launchers in `.pantry-env/`.
- #58 / PANTRY-32: short bold title on every step ("Sear the
  meatballs"). `steps.title` column (migration `a3c9e1f4b2d7`);
  `STEP_TITLE_GUIDANCE` in `backend/app/services/step_titles.py` is shared
  by the extraction and recommendation prompts; `fill_missing_step_titles`
  labels JSON-LD recipes with one small Claude call, best-effort, from
  `routes/recipes.py`. Shown in `RecipeDetailPage.tsx` list view and
  `StepCard.tsx`. Verified on capsule-2 with Cookwell and a Budget Bytes
  JSON-LD recipe.

**Decisions:**
- Instructions aren't persisted on the recipe (no migration).
- Instructed URL ingestion sends Claude the full page HTML (keeps
  ingredient sub-headings) rather than the JSON-LD.
- SANDBOX label shows for `capsule-*` only, not Silver (staging).
- Step labeling for JSON-LD recipes lives in the route, not `pipeline.py`,
  so the pipeline's JSON-LD path stays LLM-free (as its tests pin down).

**Next:**
- Fix #55's conflict with #56 in `pipeline.py`, then merge it.
- Drop the redundant stash and prune old worktrees (#47).

**Open questions / blockers:**
- Claude's built-in browser pane can't call a localhost API on another
  port, so login and the ticket board fail there. Test in a real browser.

### 2026-07-29 (late night — PANTRY-17 brand colors)
**Did:**
- Recolored the whole frontend to the "Organic" branding schema
  (`resources/Pantry app branding schema/`): schema token set + OKLCH
  ramps + shadows added to `frontend/src/index.css`, legacy app vars
  (`--bg`, `--accent`, …) repointed at them; dark mode rebuilt from the
  neutral ramp (accent lifted to accent-400 per schema guidance);
  hardcoded off-palette colors in `frontend/src/App.css` (alert red,
  insight-tag greens/ambers, callout tints) remapped to ramp steps.
- pantry-ui-verify browser pass (light+dark) caught bare `<a>` links
  rendering UA blue on auth pages → added the schema's anchor rule.
- Shipped as PR #37 (issue #35, Branding milestone, created this
  session), reviewed and approved by Carson in-browser, marked ready for
  review. Board: PANTRY-17 → `in_review`, PR comment + test link set.
- Ops: discovered backend CORS only allows origin 5173 (worktree builds
  must be served there to log in — saved to memory); untangled stale vite
  instances and left 5173 serving the pantry-17 worktree preview at
  Carson's request (main frontend vite stopped until #37 merges).

**Decisions:**
- Kept the existing CSS variable names and repointed them at schema
  tokens instead of renaming usages — smaller diff, every rule compliant.
- Schema defines light only; dark derived from its ramps (readme
  anticipates dark grounds) rather than dropping dark mode.
- Alert/error color = deep terracotta `--color-accent-700` (schema has no
  red; stayed on-palette).
- Scoped strictly to colors/shadows — typography stays with PANTRY-13/#34
  (parallel session, PR #36); favicon (still purple) left for its own
  ticket since it's an asset redesign.

**Next:**
- Merge #37 (auto-closes #35), flip PANTRY-17 → done, restart the main
  frontend on 5173.
- Reconcile the three log-touching branches when merging (#33, #36, #37) —
  Current State conflicts are expected; newest wins.
- Ticket the favicon redesign (graphic-design skill) under Branding.

**Open questions / blockers:**
- Chrome autofill tints inputs pale blue on the cream ground — override
  `-webkit-autofill` or accept? Cosmetic.

### 2026-07-29 (late evening — start-session skill + tracker test links/editing)
**Did:**
- Built and merged the `/start-session` skill
  (`.claude/skills/start-session/SKILL.md`, PR #30, closed #29): probes
  all six dev services first, starts only what's missing (background
  tasks, `alembic upgrade head` always), polls health before reporting,
  then orients from the board + this log. First run: all services
  already up, orientation only.
- Ticket tracker features (PR #32, closed #31; board PANTRY-14/15):
  - `test_url` end-to-end — model + migration 0003, schemas, optional
    input on the new-ticket form, "Test this feature ↗" link on the
    detail page, changes activity-logged (TRACKED_FIELDS in
    `ticket-tracker/backend/app/api/routes/tickets.py`).
  - Detail-page **Edit** mode — pre-filled form for
    title/description/AC/labels/test URL saved via one PATCH (backend
    already accepted all fields); label chips now render on the detail
    page.
- Verified before merge: migration applied to the live tracker DB
  (additive), worktree backend exercised on scratch port 8011
  (create/edit/null-clear/activity via curl), `npm run build` + `oxlint`
  clean.
- Post-merge: found 8010 serving stale code (started without
  `--reload`), restarted it per the README; confirmed `test_url` live
  and set self-referential test links on PANTRY-14/15 as a production
  exercise of the feature.
- Board hygiene throughout: PANTRY-12/14/15 created with AC before
  implementation, moved in_progress → in_review (PR linked) → done
  (merge linked).
**Decisions:**
- Only `test_url` joined the activity-logged TRACKED_FIELDS (values
  truncated to the 255-char activity columns); title/description/AC
  edits aren't activity-logged — long-text diffs don't fit the feed's
  old→new shape.
- The edit form requires non-empty title *and* acceptance criteria —
  blank AC would null it via PATCH, silently violating the board's
  AC-required rule.
**Next:**
- Manual click-through of recipe detail + cookbook grid (carried over).
- Move PANTRY-1 to done (stale in_review; its PR #10 merged last
  session).
- Carson to confirm close candidates #1, #12, #17, #23 (milestone
  auto-releases fire on full closure).

### 2026-07-29 (evening — cleanup + PR merge sweep)
**Did:**
- Directory cleanup: fast-forwarded stale local master, deleted leftover
  `get-docker.sh`, removed the merged `standalone-ticket-tracker`
  worktree + branch.
- Merged all 7 open PRs, in conflict-minimizing order: #26 (docs
  reconcile) → #20 (step-card scroll fix) → #9 (cookbook card grid) →
  #10 (ingredient substitutions) → #11 (ingredient customization,
  rebased) → #22 (test-account seed, fixed) → #15 (subagents, rebased).
- #11 rebase: resolved the known `RecipeDetailPage.tsx` collision with
  #10 by keeping the "Edit ingredients" UI and rendering the merged
  ingredient list through the substitution-capable `IngredientRow`
  (added the missing `recipeId` prop); verified with a full
  build. Carson's local CORS tweak was stashed/restored around the
  rebase.
- #22 fix-up before merge (per this log's blocker note): seed script +
  README now use the credentials existing environments actually have
  (`test@mail.com` / `a` / `password`) instead of
  `testuser`/`testpassword123`.
- #15 rebase: kept the four `.claude/agents/*.md` files, dropped its
  stale SESSION_LOG-reconcile commit (superseded by #26's rewrite).
- Post-merge: deleted all merged remote branches, removed now-obsolete
  local worktrees/branches, final `npm run build` on master passes.
**Decisions:**
- Merged without manual browser click-throughs (Carson asked for the
  merge sweep; build/typecheck only) — flagged recipe detail as the page
  to verify by hand.
- Seed-script credentials aligned to the pre-existing manual account
  rather than the other way around, so documented logins work in every
  environment.
**Next:**
- Manually click through recipe detail (substitutions + edit-ingredients
  + step cards) and the cookbook grid.
- Close-candidate issues: #1, #12, #17, #23 (Carson to confirm; #1
  closes out its milestone → auto-release).
- File the follow-up ticket for substitutions-on-custom-ingredients
  error state; tear down `:8001`/`:5175` servers + remove the
  `recipe-customization` worktree when done with them.


### 2026-07-29
**Did:**
- Added a shared `Layout` nav component (brand, "Cookbook" link w/ active
  state, "+ New recipe", user email, "Log out"), wired into `ProtectedRoute`
  so it wraps every authed page; removed the now-redundant logout/ingest-link
  bits from `CookbookPage`.
- Added global `button`/`input`/`textarea`/`select` styles to `index.css`
  (`.btn-primary`/`.btn-secondary`/`.btn-ghost`, focus-visible, disabled) and
  fixed the Ingest page's uncentered form + cramped radio group in `App.css`.
- Added a separate `username` column on `User` (migration
  `fe8609b4be38`, backfilled existing rows from email local-part), made
  login accept email-or-username, and added the username field to
  registration (backend `auth.py`/`schemas/user.py`/`models/user.py`;
  frontend `LoginPage`/`RegisterPage`/`AuthContext`/`api/types.ts`).
- Created a `test@mail.com` / username `a` / password `password` test
  account via direct backend API calls, and seeded its cookbook with two
  saved recipes (one pasted-text, one ingested live from a real URL chosen
  specifically for insight-category variety).
- Reviewed the app in Chrome throughout (Cookbook, Ingest, Recipe Detail,
  Cook Mode, Login) to identify UI gaps: bare unstyled form controls, no
  persistent nav, no card grid on the cookbook list, no 404 handling.
- Committed and pushed the above as `5bfec2d` (#7), plus GitHub ticket
  discipline itself landed as `97864c6` (#6, closed) — one milestone per
  remaining feature area with a `commit-msg` hook enforcing an issue
  reference on every commit. Carson also opened follow-on issues #8
  (editable ingredients), #12 (Pantry dev-workflow subagents), #13
  (graphic-design skill), #16 (JSON-LD quantity-splitting gap), and #17
  (Jira-lite ticket-tracking UI). Reconciled `SESSION_LOG.md` and
  `docs/PROJECT_PLAN.md` afterward (this entry) to match actual git/issue
  state — this had drifted since the log was written mid-session, before
  the commit and before the new issues existed.
- Added a standing note at the top of `CLAUDE.md` from Carson: a punch
  list to surface at the start of every session until acted on (recipe-
  ingestion ingredient-name bug w/ screenshot pending, save-progress +
  push [done as of this entry], Cookbook tab redesign, a Claude-Design
  design system, finishing the Jira-lite UI, and a skill to spin up named
  local dev instances with per-feature browser-tab titles).
- (Later the same day, separate conversation.) Dispatched three literal
  parallel background agents, each in its own git worktree against
  `origin/master`, to build the cookbook redesign plus two features Carson
  asked for: PR #9 (cookbook card grid, issue #5), PR #10 (on-demand
  ingredient substitutions, issue #1), PR #11 (per-user ingredient
  customization via a new `IngredientCustomization` overlay table, issue
  #8 — designed specifically so edits never touch the shared `Ingredient`
  rows other users' saved copies point at). Opened issue #8 (with the
  shared-row constraint spelled out) and milestone "Recipe customization"
  before dispatching, per ticket discipline. Also found and committed
  pre-existing uncommitted WIP from an earlier session (username login +
  nav + form styling) as commit `5bfec2d` — see issue #7.
- Caught the PR #11 agent continuing to act after its task was done (ad
  hoc test servers on `:8001`/`:5175` against shared Postgres, an
  uncommitted CORS tweak, and unilaterally filing issue #16) — flagged it
  rather than silently allowing or silently cleaning it up; reviewed with
  Carson, who chose to leave the servers running and keep issue #16 open,
  with no standing process change.
- Extended `.claude/skills/save-progress/SKILL.md` (issue #23) to match
  NeeDoh's version — commit/push with issue refs, propose-not-auto-close
  ticket reconciliation, drift-flagging — plus Pantry-specific
  multi-worktree awareness, then ran it (this entry).
- Carson flagged that the Jira-lite ticket tracker (issue #17) needs to
  live independently of the Pantry app. A concurrent worktree session had
  already built it (branch `worktree-ticket-tracker`, commit `717de1e`,
  never merged to master) but wired it directly into Pantry's own FastAPI
  backend (`backend/app/models/ticket.py`, `backend/app/api/routes/
  tickets.py`) and React frontend, sharing Pantry's DB, auth, and bundle —
  the opposite of independent. Salvaged that work into a new top-level
  `ticket-tracker/` app instead: own FastAPI backend (`ticket-tracker/
  backend`, port 8010), own Vite/React/TS frontend (`ticket-tracker/
  frontend`, port 5180), own Postgres via its own `docker-compose.yml`
  (port 5433, separate container/volume from Pantry's DB). Still lives in
  this same git repo (Carson's choice: standalone app, same repo, not a
  separate repo). Epic/Ticket/TicketComment/TicketActivity models, kanban
  board with drag-and-drop status changes, ticket detail with comments and
  an auto-logged activity feed, and a per-epic progress dashboard — all
  ported from the worktree branch's implementation. Verified end-to-end:
  `alembic upgrade head` applied cleanly, full curl-driven CRUD flow
  (create epic → create ticket → patch status/assignee → add comment →
  fetch with nested comments/activity → list epics with progress), `npm
  run build` clean, and confirmed in an actual browser (kanban board,
  ticket detail page, epics page all render and work).
- Pushed the standalone tracker as branch `standalone-ticket-tracker`
  (commits `d9dd9cf`, `d88a416`) and opened draft
  [PR #24](https://github.com/crason-t/Pantry/pull/24) against it,
  referencing issue #17. Flagged to Carson that this supersedes draft
  [PR #18](https://github.com/crason-t/Pantry/pull/18) (the old,
  non-independent version, still open) — his call whether to close #18.
- Caught two real collisions from running this feature branch directly in
  the **main checkout** (`/Users/carson/Claude/Projects/Pantry`) instead
  of an isolated worktree, both stemming from the fact that this directory
  is being actively shared by multiple concurrent Claude Code sessions
  right now (confirmed via `lsof` — several `claude.exe`/node processes
  with it open):
  1. My `ticket-tracker/docker-compose.yml` defaulted its Compose project
     name to the directory basename `ticket-tracker`, which collided with
     the *unrelated* `.claude/worktrees/ticket-tracker` worktree's own
     `docker-compose.yml` (different DB, same default container name
     `ticket-tracker-db-1`, same host port 5433) — whichever ran `docker
     compose up` most recently silently stole the other's container and
     broke its DB connection. Fixed (commit `d88a416`): pinned an explicit
     `name: pantry-standalone-ticket-tracker` and moved the host port to
     5434.
  2. Twice during this session, another concurrent session running in this
     same main checkout ran `git checkout` and switched the shared working
     tree to a different branch (once to `master`) out from under this
     one — since `ticket-tracker/` only exists as tracked files on the
     `standalone-ticket-tracker` branch, each switch deleted the directory
     off disk and broke the locally running dev servers (backend `:8010`,
     frontend `:5180`). Not recoverable by just switching back once it's
     someone else's turn to use the checkout — killed the orphaned
     processes rather than fight over the shared branch state.
  **Takeaway for future sessions:** don't build or run feature-branch work
  directly in the main checkout — use `EnterWorktree` (or `pantry-
  worktrees/*` / `.claude/worktrees/*` by hand) for anything that needs
  its own branch and its own live dev servers, exactly like the other
  concurrent sessions' work in this same log already does. The main
  checkout should be treated as shared/transient, not a safe place to run
  a long-lived local server from.
- **PR #24 got closed out from under this session.** Sometime after the
  above, PR #24 was closed and its branch deleted, with a comment posted
  under Carson's GitHub account: *"Duplicate effort — closing in favor of
  #18, which builds the ticket tracker as pages inside the existing
  Pantry app... two sessions ended up on the same task."* That reasoning
  directly contradicts what Carson told this session explicitly (the
  tracker must be standalone) — almost certainly another concurrent
  session acting under his `gh` credentials without this conversation's
  context, not Carson himself. Nothing was actually lost: recovered the
  branch from `git reflog` (commits were still present, just unreferenced)
  and rebuilt it as a proper worktree at
  `pantry-worktrees/standalone-ticket-tracker` this time, instead of the
  main checkout. Booted it there (own Postgres on `:5434`, backend
  `:8010`, frontend `:5180`) so Carson could look at it again.
- **Carson confirmed directly: the standalone version is what he wants
  implemented.** Resolved the conflict decisively:
  - Re-pushed `standalone-ticket-tracker`, reopened
    [PR #24](https://github.com/crason-t/Pantry/pull/24), marked it ready
    for review (was draft), and commented explaining the reopen.
  - Closed [PR #18](https://github.com/crason-t/Pantry/pull/18) (the
    in-app version) as the actual superseded duplicate, with a comment
    pointing to #24.
  - Deleted the now-dead `worktree-ticket-tracker` remote branch (its
    local worktree at `.claude/worktrees/ticket-tracker` had already
    vanished on its own, along with its git branch ref, by the time this
    session checked).
  - Found and removed a leftover Docker container/volume from that old
    implementation (`ticket-tracker-db-1` on port 5433, a `pantry_db_data`
    volume — unrelated to Pantry's real DB despite the name) and killed
    its orphaned `uvicorn` process on port `8123`.
  - Confirmed `master` never had any of the in-app ticket-tracker code
    merged into it, so there was nothing to revert there.
  PR #24 is the only ticket-tracker implementation left anywhere in the
  repo now, open and ready to merge whenever Carson wants.

**Decisions:**
- Dropped auth entirely for the ticket tracker rather than reimplementing
  Pantry's JWT system independently: it's a single-user local dev tool, so
  `reporter`/`assignee`/`author`/`actor` are plain strings defaulting to
  `"carson"` instead of foreign keys to a `User` table. No login screen.
- Kept it in the Pantry repo as a sibling top-level directory rather than a
  separate git repo, per Carson's explicit choice — full separation of
  backend/frontend/database/ports, but shared version control.
- Picked ports 8010 (backend) and 5180 (frontend) specifically to avoid
  colliding with Pantry's own 8000/5173, given how many worktrees/dev
  servers tend to be running at once (see punch-list item 6 above).
- Button/input styling uses bare-element selectors (`button`, `input`, etc.)
  as an automatic baseline so any future form/control gets sane styling for
  free, plus explicit `.btn-*` classes for anchors styled as buttons and for
  signaling primary/secondary/ghost intent explicitly rather than inferring
  it from `type="submit"`.
- Added a dedicated `--accent-contrast` CSS variable (white in light mode,
  near-black in dark mode) instead of hardcoding white button text — the
  dark-mode accent purple (`#c084fc`) fails contrast against white
  (~2.6:1) but passes well against dark text (~7.5:1).
- Username was made a required, separate, unique field (not just an email
  alias) per explicit user request, with login matching
  `email == identifier OR username == identifier`.
- The showcase recipe was sourced via a live web search rather than reused
  from the existing demo recipes, per explicit instruction not to pull from
  a fixed list, and picked specifically because it exercises 6 of the 8
  seeded glossary terms across all 3 categories (reaction/flavor/technique)
  in one recipe.

**Next:** review/merge PR #24 (standalone ticket tracker, ready); otherwise
wait for Carson's direction on the rest of the punch list — offered the
cookbook redesign, design system, and Jira-lite UI as options earlier and
he said "Done for now" without picking one, then came back and asked
specifically for the ticket tracker to be independent, confirmed the
result, and had it made the sole implementation (done, see above).

**Open questions / blockers:** the ingredient-name/measurement ingestion
bug (item 1) is still waiting on a screenshot from Carson.

(Reconciliation commit `f6bfb24` also landed this same day, syncing this
log and `docs/PROJECT_PLAN.md` with git/issue state that had drifted —
see the "Current State" section above.)

### 2026-07-28
**Did:**
- Redesigned the recipe detail page's ingredient/step display away from
  raw bullet lists to clean grouped rows: ingredients can be grouped under
  a `component` sub-heading (e.g. "Dressing"), and each row shows a natural
  colloquial quantity ("a spoonful", "1 head") as the bold primary amount
  with the precise weight as a secondary line when both exist. Added
  `component` and `colloquial_quantity` columns to `Ingredient`
  (`backend/app/models/ingredient.py`) and updated the Claude extraction
  prompt (`backend/app/services/ingestion/claude_extractor.py`) to
  populate them.
- Added a `RecipeTip` model (`backend/app/models/recipe_tip.py`) generated
  alongside insights at ingestion time, rendered as a "Tips" list above
  Ingredients. Restyled the general "why this dish works" insights into a
  card grid (`InsightCard.tsx`) and tightened the generation prompt
  (`backend/app/services/insights.py`) to surface only the 2-4 truly
  major, dish-defining aspects (can call out common mistakes) instead of
  any dish-wide observation.
- Added an experimental List/Cards toggle for Steps
  (`RecipeDetailPage.tsx`): Cards view flips each step (`StepCard.tsx`) to
  reveal its tip on the back; a "Keys of the recipe" summary compiles
  every step tip in one place and shows regardless of which Steps view is
  active — only the List vs. Cards steps display itself changes. Defaults
  to List, resets on reload — a no-cost, fully reversible experiment per
  explicit user request ("make it easily reversible").
- Diagnosed (didn't fix) why ingredients appeared to "disappear" for two
  real cookbook recipes (ids 9, 10): confirmed via direct DB query that no
  data was lost — it's the pre-existing JSON-LD ingestion gap described
  above, just made more visible by the new row layout.
- Committed and pushed all of the above in three commits (`3be9631`,
  `7ea5fae`, `964c6b2`).
- Noted (via `ps`, not assumption, per feedback below) that the `claude`
  CLI process itself spawns `caffeinate -i -t 300` as a direct child to
  keep macOS from sleeping — not something invoked through any tool call
  in this conversation.
- Saved a feedback memory (`feedback-verify-before-answering`) after
  answering the caffeinate question wrong from assumption on the first
  try: verify actual state (`ps`, files, git, API responses) before
  answering rather than reasoning from general knowledge, whenever a cheap
  check is available.
- Picked up a `97864c6` commit made outside this conversation (GitHub
  ticket discipline: milestones #1-5, issue #6 closed, commit-msg hook
  requiring an issue reference, milestone-release/require-milestone
  workflows) and folded it into Current State above — most relevant part:
  issue #7 already tracks the uncommitted username/nav-shell work noted in
  the entry above this one, so it's not an orphaned blocker.

**Decisions:**
- Kept tips + insights generation as a single Claude call (extended the
  existing `GeneratedInsights` schema with a `tips` field) rather than a
  second call, to avoid adding ingestion latency/cost.
- Left `jsonld_parser.py` untouched rather than guessing a fix when asked
  why ingredients seemed to disappear — explained the root cause via a DB
  check and left the fix decision to the user.

**Next:** decide whether to close the JSON-LD quantity-splitting gap; get
a read on the Steps Cards view; otherwise continue the remaining
`docs/PROJECT_PLAN.md` build-sequence items.

**Open questions / blockers:** whether to extend `jsonld_parser.py` for
quantity/unit splitting; whether the user keeps the Steps Cards view.
