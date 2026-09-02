# pdsw-pr-tools

Pull-request dashboards and guided PR walkthroughs for Sonos software teams, hosted on
private GitHub Pages.

**→ [stunning-adventure-2yr28mr.pages.github.io](https://stunning-adventure-2yr28mr.pages.github.io/)**

Any Sonos-Inc member signed in to GitHub can open it. The `SW-All-Org` team has `push`
here, so you can add or change pages without asking anyone.

## The pages

| Page | What it answers |
|---|---|
| [`/`](https://stunning-adventure-2yr28mr.pages.github.io/) | **My PR status** — your open PRs across the org, sorted by what needs attention: failing checks, changes requested, merge conflicts, unresolved review threads. `?user=<login>` shows someone else's queue. |
| [`/open-prs.html`](https://stunning-adventure-2yr28mr.pages.github.io/open-prs.html) | **Open-PR backlog** — every open PR as a dot on a log age axis, one row per author, plus age bands and thresholds for *time since opened* and *time since last modified*. Click a bar to list the PRs behind it. |
| [`/cycle-time.html`](https://stunning-adventure-2yr28mr.pages.github.io/cycle-time.html) | **Review cycle time** — how long a PR waits between becoming reviewable and its first approval, trended by month (median / p75 / p90), with volume, review coverage, distribution, and a breakdown by PR size. |
| [`/pr-professor/`](https://stunning-adventure-2yr28mr.pages.github.io/pr-professor/) | **Guided PR walkthroughs** — a big diff reordered into steps a reviewer can follow, each explained beside its hunk, with deep links back to the PR for commenting. |

## How it works

**There is no backend and no build step.** Each page is a single self-contained HTML file
that calls the GitHub GraphQL API **from the viewer's own browser, with the viewer's own
token**. The token lives in `localStorage` under `prdash_token` and is shared by every
page, so one paste covers all of them:

```bash
gh auth token     # paste the output into the page's "Token…" panel
```

No `gh`? A **classic** token with the `repo` scope works — after creating it, use
*Configure SSO → Authorize* for Sonos-Inc or it will 401 on private repos. Fine-grained
tokens against an org often need owner approval first.

Two constraints drove that design, and they are worth understanding before proposing a
cron job or a baked snapshot:

- **These are private repos.** A snapshot committed here would go stale *and* widen who
  can see the data. Fetching per-viewer means the page can only ever show you what you
  could already see on GitHub, and nothing sensitive is stored in the repo or in Actions.
- **A private Pages site is never told who is viewing it.** The auth gate proves you are
  an org member with read access, but passes the page no username. So a per-viewer token
  is the only way to serve everyone from one static page. GitHub's OAuth device flow
  cannot rescue this either: `github.com/login/device/code` sends no CORS headers, so a
  static page cannot complete a token exchange. (`api.github.com/graphql` *does* send
  `access-control-allow-origin: *`, which is why the API calls themselves work.)

## Repo layout

Three different conventions live here. Knowing which one a file follows tells you where
to edit it.

| Path | Authored or generated | Mechanism |
|---|---|---|
| `src/*.html` | **authored** | `deploy.yml` copies them into `docs/` at deploy time. `docs/index.html` is gitignored for exactly this reason. |
| `docs/open-prs.html`, `docs/cycle-time.html` | **generated, committed** | Written by a Claude Code skill's `publish.sh` from an asset that lives in the skill, not here. |
| `walkthroughs/**.json` → `docs/pr-professor/**` | **authored data → generated pages** | The JSON is the record of a walkthrough; the HTML is rendered from it by the `pr-professor` publish script. |

**Never hand-edit anything under `docs/`.** It is the Pages artifact. The one file that
looks like an exception isn't: `docs/index.html` is gitignored and comes from
`src/index.html`.

## Deploying

Push to `main`. [`.github/workflows/deploy.yml`](.github/workflows/deploy.yml) assembles
`docs/` (copying `src/*.html` in) and publishes it. There is nothing to compile, so a
deploy usually finishes in well under a minute.

## Changing a page

| Page | Source of truth | To publish |
|---|---|---|
| `/` (PR status) | `src/index.html` **in this repo** | edit it and push |
| `/open-prs.html` | `open-prs-page` skill → `assets/open-prs.html` | `~/.claude/skills/open-prs-page/scripts/publish.sh` |
| `/cycle-time.html` | `pr-cycle-time` skill → `assets/cycle-time.html` | `~/.claude/skills/pr-cycle-time/scripts/publish.sh` |
| `/pr-professor/*` | `pr-professor` plugin (in `ai-bazaar`) | its `scripts/publish.py` |

Each publish script clones this repo if needed, substitutes the default search scope,
commits, pushes, waits for the deploy, and prints the live URL. Each skill's `SKILL.md`
documents the design constraints for its page — read it before changing chart behaviour,
because several decisions there are load-bearing and look arbitrary from the outside.

### Adding a new page

1. Put the authored HTML in `src/` (it gets copied to `docs/` automatically) — or, if a
   tool generates it, have that tool write to `docs/` and commit.
2. Reuse the token panel and the `prdash_token` key from an existing page so viewers don't
   need a second token.
3. Add it to the footer links on the sibling pages, and to the table above.

No workflow change is needed; `deploy.yml` uploads all of `docs/`.

## Gotchas

- **The publish scripts refuse to run if anything under `docs/` is dirty** — not just
  their own page. Since several tools publish into the same directory, an uncommitted
  change to a *different* page will abort your publish. The error names the file.
- **The publish scripts hard-code this repo's name.** It was renamed once already (from
  `pr-dashboard-ronkuper`), which meant editing each of them. The Pages host survived that
  rename — the slug is random per repo, not derived from the name — so old links still work.
- **GitHub search caps any query at 1000 results.** Pages that could exceed it window
  their queries and say so in the footer when a result set is truncated.
- **GitHub's API returns intermittent 502s** under sustained querying, and its 5xx pages
  arrive *without* CORS headers — so the browser console reports them as
  "No 'Access-Control-Allow-Origin' header" rather than as the 502 they are. The pages
  retry them and report the count; console noise of that shape is expected and does not
  mean anything is misconfigured. It cannot be suppressed from JavaScript.
- **A cold load can be slow.** The cycle-time page reads per-PR review history, which the
  API charges per PR, so a multi-year window takes minutes on first load. Completed months
  are cached in `localStorage`, so later visits refetch only the current month.
