# Security review checklist, scanner recipes & report template

## 1. Automated scanner recipes (run read-only first)

| Check | Suggested command |
|-------|-------------------|
| Repo routes, sinks, CORS, CI & redacted secrets | `python scripts/security_surface_scan.py <repo>` |
| Git history secret scan | `gitleaks detect --source . --redact` |
| Static security rules | `semgrep --config auto .` |
| Dependency CVEs | `npm audit --omit=dev` / `pip-audit` / `cargo audit` / `trivy fs .` |
| Client bundle check | Search built JS for `SECRET`, `PRIVATE`, `SERVICE_ROLE`, `sk_live` |

If live staging/deployed config is inaccessible, audit IaC (`terraform/`, `Dockerfile`, `k8s/`, `.env.example`, CI YAML) and hand the user a concrete list of deployed checks to run themselves.

## 2. Mandatory Route × Actor Authorization Matrix

List **every** discovered route, RPC, GraphQL field, or storage table. Cite exact `file:line` enforcement, or mark `MISSING`:

| Route / Operation | Anon | User (own) | User (other / IDOR) | Admin | Service / Agent | Enforcement (`file:line` or `MISSING`) |
|-------------------|------|------------|---------------------|-------|-----------------|----------------------------------------|
| | allow / deny | allow / deny | deny | allow | scoped | |

## 3. Focused security checks (beyond the scanner)

- **Auth & sessions:** strong hashing, MFA for privileged roles, server-side revocation, secure cookie flags (`HttpOnly`, `Secure`, `SameSite=Lax|Strict`).
- **CSRF & CORS:** state-changing cookie-auth endpoints protected against CSRF; never combine `Access-Control-Allow-Origin: *` with credentials.
- **Injection & mass assignment:** parameterized SQL/ORM, context-aware output encoding, explicit field allowlists on create/update payloads (no spreading raw request bodies into DB writes).
- **SSRF & outbound calls:** validate schemes/hosts, block private/link-local IPs including cloud metadata (`169.254.169.254`), re-check after DNS/redirects.
- **Concurrency / TOCTOU:** atomic DB transactions/locks for balances, quotas, coupon redemption, and one-time tokens.
- **Multi-tenant isolation:** tenant ID enforced in DB queries, **caches, queues, background jobs, and RAG retrieval filters** (pre-retrieval auth — never filter private chunks after sending them to the LLM).
- **Secrets & config:** no secrets in git history, client bundles, error messages, or logs; separate staging vs prod keys; rotation plan.
- **CI/CD & supply chain:** no unvetted `pull_request_target`, SHA-pinned Actions, lockfiles committed, dependencies vetted (`tool-scout`).
- **Abuse & recovery:** rate limits on auth/expensive endpoints, upload size/type checks, audit logs without sensitive payloads, tested backups.

## 4. Report & risk-acceptance template

```markdown
# Security Review — <scope> (<date>, commit <sha>)

## Surface summary
- Assets, actors, entry points, trust boundaries, what was NOT accessible (e.g., live prod).

## Route × Actor Matrix
(paste table above)

## Findings (sorted Critical -> High -> Medium -> Low)
- **[SEVERITY] Title** — `file:line`
  - Impact / exploit path:
  - Evidence (redacted):
  - Recommended fix + regression test:

## Decisions & accepted risk (requires named sign-off)
- **Fix now:**
- **Accept risk (owner + reason + expiry date):**
- **Out of scope / deferred:**
```
