# Session startup - reference

## Generic MCP probe table

One lightweight, read-only call per server: enough to confirm the connection
is alive and authenticated. Repo-specific pass criteria (which site, tenant,
subscription or project must appear) live in the workbench's
`workbench.config.json` under `mcp_probes`, so this file stays generic.

| Signal in session text | Server | Probe call | Notes |
| --- | --- | --- | --- |
| Confluence, Jira, wiki page ids | Atlassian | `getAccessibleAtlassianResources` (no arguments) | PASS if the expected site is listed. Many other Atlassian tools need a `cloudId`, so they are not no-argument probes. |
| Azure subscriptions, tenants, resource names | Azure | `subscription_list` (pass `tenant` when the config names one) | PASS if the expected subscription is listed and enabled. |
| Azure DevOps, ADO, pipeline or build ids | Azure DevOps | `core_list_projects` with **no filter** | A name filter has returned an empty list even when the project exists, so do not filter. |
| Notion page or database ids | Notion | `notion-get-self` (no arguments) | Confirmed 2026-11-30: returns the workspace and user. Check the workspace is the expected one. |
| Coralogix, DataPrime | Coralogix | A 1-row `query_dataprime` over the last hour, or the lightest list call the server exposes | No dedicated probe confirmed yet; record the one that works. |

When a probe's tool name differs in the connected client, use the nearest
equivalent read call and update this table or the workbench config in the
same session.

## `mcp_probes` config shape

```json
"mcp_probes": [
  {"server": "Notion", "probe": "notion-get-self", "pass": "workspace is the personal workspace"}
]
```

`pass` is plain text the agent checks against the probe result. Add `notes`
for known false failures, such as a server whose token issues surface on some
tools while the probe still succeeds.

## Auth-failure shape to watch for

Treat any of these as "needs reauthentication" (stop per SKILL.md step 5):

- HTTP 401 or 403 in the tool's error payload.
- "not authenticated", "unauthorized", "invalid token", "consent required".
- A pattern the workbench config's `mcp_probes` notes describe as a token
  issue for that server.

Anything else (timeout, empty result, malformed response) is a warning for
the readiness report, not a stop condition.
