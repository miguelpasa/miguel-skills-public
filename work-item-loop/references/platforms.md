# Platform adapters

Steps in `SKILL.md` are platform-neutral. Use this file to map each action to the tooling
of the detected platform. Prefer an authenticated MCP connector if one is available;
otherwise the CLI. If a flag below fails, check `--help` for the installed version rather
than guessing. If no tool is authenticated, report it and stop.

> **Shell note (Windows PowerShell 5.1):** examples below use POSIX quoting (`$(...)` and
> single-quoted multi-line args). On PowerShell, capture command output in a variable
> (`$me = jira me`) and pass GraphQL/JSON bodies via a temporary file (`-F query=@q.graphql`)
> instead of inline single quotes.

## Detection

| Signal | Platform |
|---|---|
| remote or URL on `github.com` (or GHE host), item `#123` | GitHub (`gh`) |
| remote or URL on `gitlab.com` / self-hosted GitLab, item `#123` | GitLab (`glab`) |
| key like `PROJ-123`, URL `*.atlassian.net/browse/…` | Jira (Atlassian MCP or [`ankitpokhrel/jira-cli`](https://github.com/ankitpokhrel/jira-cli) — note `go-jira` and `acli` use different flags) |
| remote/URL on `dev.azure.com` or `*.visualstudio.com`, numeric work item id | Azure DevOps (`az boards`, `az repos`) |

Tracker and code host can differ (e.g. Jira + GitHub). Use the tracker table for item
actions and the code-host table for branch/PR actions.

## Tracker actions

| Action | GitHub | GitLab | Jira (`ankitpokhrel/jira-cli`) | Azure DevOps |
|---|---|---|---|---|
| List my open items | `gh issue list --assignee @me --state open --limit 1000` | `glab issue list --assignee=@me --per-page 100` (repeat with `--page`) | `jira issue list -a"$(jira me)" -s~Done` | `az boards query --wiql "SELECT [System.Id],[System.Title] FROM workitems WHERE [System.AssignedTo] = @Me AND [System.State] NOT IN ('Closed','Done','Removed')"` |
| View item + comments | `gh issue view N --json title,body,state,labels,assignees,comments` | `glab issue view N --comments` | `jira issue view KEY --comments 50` | `az boards work-item show --id N` (comments via `az devops invoke --area wit --resource comments`) |
| Epic children | `gh api --paginate repos/{owner}/{repo}/issues/N/sub_issues` (or task list in body) | Work Items GraphQL query (below) | `jira issue list -P EPIC-KEY` | `az boards work-item relation show --id N` (Child links) |
| Blockers | `gh api --paginate repos/{owner}/{repo}/issues/N/dependencies/blocked_by` if enabled; else "blocked by #…" in body/comments | linked issues `is blocked by` | issue links `is blocked by` | `Predecessor` relations |
| Existing work | `gh issue develop --list N`; `gh pr list --state all --search "N in:title,body"` | `glab mr list --all --search "N"` | search the code host for `KEY` in PR titles and branches (`git ls-remote --heads origin "*KEY*"`) | `az boards work-item relation show --id N` (branch and PR links) |
| Assign to me | `gh issue edit N --add-assignee @me` | `glab issue update N --assignee @me` | `jira issue assign KEY "$(jira me)"` | `az boards work-item update --id N --assigned-to <user email>` |
| Comment | `gh issue comment N --body-file f` | `glab issue note N -m …` | `jira issue comment add KEY "…"` | `az boards work-item update --id N --discussion "…"` |
| Edit checkpoint comment | `gh api -X PATCH repos/{owner}/{repo}/issues/comments/ID -F body=@f` | `glab api -X PUT projects/:id/issues/N/notes/ID -f body=…` | edit via Atlassian MCP / REST | edit via `az devops invoke` (wit comments) |
| Close after merge | auto via closing keyword | auto via closing keyword | `jira issue move KEY "Done"` unless automation does it | auto if PR completed with work-item transition; else `az boards work-item update --id N --state Closed` |

## Code-host actions

| Action | GitHub | GitLab | Azure DevOps |
|---|---|---|---|
| Default branch | `gh repo view --json defaultBranchRef -q .defaultBranchRef.name` | `glab repo view -F json` (`default_branch`) | `az repos show -r <repo> --query defaultBranch` |
| PR template | `.github/pull_request_template.md`, `.github/PULL_REQUEST_TEMPLATE/` | `.gitlab/merge_request_templates/` | `.azuredevops/pull_request_template.md`, `docs/`, root |
| Open PR/MR | `gh pr create --base B --title … --body-file f --assignee @me` | `glab mr create --target-branch B --title … --description … --assignee @me` | `az repos pr create --target-branch B --title … --description … --work-items N` |
| Closing link | `Closes #N` in body (Jira: put `KEY` in title/branch) | `Closes #N` in description | `--work-items N` (+ complete with transition) |
| Request AI review | `gh pr edit N --add-reviewer @copilot` (or `gh api -X POST repos/{owner}/{repo}/pulls/N/requested_reviewers -f 'reviewers[]=copilot-pull-request-reviewer[bot]'`); CodeRabbit: comment `@coderabbitai review` | assign GitLab Duo as reviewer: `glab mr update N --reviewer GitLabDuo` (or comment `/assign_reviewer @GitLabDuo`) | no native AI reviewer — use the repo's configured bot if any, else self-review |
| Verify request recorded | `gh pr view N --json reviewRequests,reviews` | `glab mr view N -F json` (`reviewers`) | `az repos pr reviewer list --id N` |
| Read all findings | `gh pr view N --json reviews,comments` + review threads GraphQL query (below) | `glab api --paginate projects/:id/merge_requests/N/discussions` | `az devops invoke --area git --resource pullRequestThreads` |
| Reply to thread | `gh api -X POST repos/{owner}/{repo}/pulls/N/comments/REST_DB_ID/replies -f body=…` (use REST `databaseId`, **not** GraphQL node `id`) | `glab api -X POST projects/:id/merge_requests/N/discussions/D/notes -f body=…` | `az devops invoke` (thread comments, POST) |
| Resolve thread | GraphQL `resolveReviewThread(input:{threadId: GRAPHQL_NODE_ID})` | `glab api -X PUT "projects/:id/merge_requests/N/discussions/D?resolved=true"` | set thread `status` to `fixed`/`closed` via `az devops invoke` (PATCH) |
| Head commit | `gh pr view N --json headRefOid` | `glab mr view N -F json` (`sha`) | `az repos pr show --id N --query lastMergeSourceCommit.commitId` |
| Merge (after approval) | `gh pr merge N --squash --match-head-commit SHA` (or `--merge` / `--rebase`) | `glab mr merge N --sha SHA --auto-merge=false --yes` (add `--squash` or `--rebase` per repo) | Re-check `lastMergeSourceCommit.commitId` immediately before `az repos pr update --id N --status completed --transition-work-items true` — note Azure DevOps CLI lacks atomic SHA pinning, so re-verify commit after completion and report if a race occurred |
| CI status | `gh pr checks N` | `glab ci status` / `glab mr view N -F json` (`head_pipeline`) | `az repos pr policy list --id N` |
| Mergeability | `gh pr view N --json mergeable,mergeStateStatus` | `glab mr view N -F json` (`detailed_merge_status`) | `az repos pr show --id N --query mergeStatus` |

## Queries

Both return one page at a time. Do not act on a partial list.

**GitHub review threads** (`--paginate` follows the pages). GraphQL `id` resolves a
thread; **`databaseId`** of its first comment is the `REST_DB_ID` for replying:

```
gh api graphql --paginate -f owner=OWNER -f repo=REPO -F pr=N -f query='
query($owner:String!,$repo:String!,$pr:Int!,$endCursor:String){
  repository(owner:$owner,name:$repo){ pullRequest(number:$pr){
    reviewThreads(first:100,after:$endCursor){
      pageInfo{ hasNextPage endCursor }
      nodes{ id isResolved comments(first:100){ nodes{ databaseId body path author{ login __typename } } } }
    }}}}'
```

An `author.__typename` of `Bot` marks an automated reviewer.

**GitHub checkpoint integrity check** (verify both `author` AND `lastEditedBy` / edit history before trusting a resumed approval — another admin can edit a comment without changing `author`):

```
gh api graphql -f id=COMMENT_NODE_ID -f query='
query($id:ID!){ node(id:$id){ ... on IssueComment { author{ login } lastEditedAt userContentEdits(first:5){ nodes{ editor{ login } editedAt } } } } }'
```

**GitLab epic children** (the Epics REST API is deprecated). Use the group path for
group-level Epics, or the full `group/project` path for project-level work items. While
`hasNextPage` is true, repeat with `children(first:100, after:"<endCursor>")`:

```
glab api graphql -f query='
query{ namespace(fullPath:"GROUP_OR_PROJECT_PATH"){ workItems(iid:"N"){ nodes{ widgets{
  ... on WorkItemWidgetHierarchy{ children(first:100){
    pageInfo{ hasNextPage endCursor }
    nodes{ iid title state webUrl namespace{ fullPath } }
  }}}}}}}'
```

## Other trackers

For Linear, Shortcut, etc.: use the available MCP connector or CLI and map the same
actions (list mine, view, children, blockers, assign, comment, edit comment, close). If an
action has no equivalent, say which one and how you handled it.
