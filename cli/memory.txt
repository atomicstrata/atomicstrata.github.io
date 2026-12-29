# Memory commands

Store, find, inspect, package and delete memories with `am memory`, then use the same commands in scripts. This guide covers `am` 0.5.0.

Start with [`am init`](/quickstart) in a Hosted Cloud test project. The examples use Bash. For [Connected Local](/open-source/quickstart), see the identity instructions below before writing.

Practice with synthetic data

Use a test project and a test user ID. Never store passwords, tokens or raw transcripts. Text passed as an argument can remain in shell history and be visible in process listings; use `--stdin` or `--file` for private content.

## 1. Choose the destination and user

```bash
am --version
am config profile show
```

For Hosted Cloud, choose a fresh test identity in this shell:

```bash
unset ATOMICMEMORY_SCOPE_THREAD ATOMICMEMORY_SCOPE_NAMESPACE
unset ATOMICMEMORY_SCOPE_AGENT_ID ATOMICMEMORY_SCOPE_WORKSPACE
export ATOMICMEMORY_SCOPE_USER="cli-test-$(date +%s)"
echo "$ATOMICMEMORY_SCOPE_USER"
```

Check that the profile points to your test project, and note the user ID. You need the same ID to read or delete what you write.

Set the user explicitly. On Hosted Cloud, the CLI uses the literal user `default` when you don't, so everyone sharing the project shares those memories. On Connected Local, it uses your signed-in identity when available and otherwise `default`. With a Connected Local JWT, skip the test ID export and run `unset ATOMICMEMORY_SCOPE_USER` to use the bound identity. Use a disposable instance for the exercise.

A user ID selects memories; it does not authorize access. Anyone with a project key can query other user IDs in that project. Use separate projects for privacy.

Global options go before `memory`

Write `am --scope-user alice memory list`, not `am memory list --scope-user alice`. The same applies to `--profile`, `--output` and `--agent`. Options such as `--limit` go after the subcommand.

## 2. Store a memory

Save a note in your test project:

```bash
am memory ingest "For test trip C17 I prefer an aisle seat."
```

The default mode extracts facts from your note. If you already ran the [CLI quickstart](/cli), you can reuse its user ID and trip code instead.

## 3. Find and inspect it

```bash
am memory search "Which seat for test trip C17?" --limit 5
am -o json memory list --limit 20
```

Find the entry with your trip code and copy its full `id`. Replace the placeholder below. Keep the same terminal open for cleanup.

```bash
memory_id="PASTE_THE_FULL_ID_HERE"
am memory get "$memory_id"
```

-   `search` ranks memories by meaning. Add `--fast` to use the fast search endpoint.
-   `list` shows stored records without a query. A limited list does not prove that a memory is absent.
-   `get` returns one record by its full ID.

To check recall in a new session, open another terminal, export the same `ATOMICMEMORY_SCOPE_USER` value and repeat the search. The result should contain trip C17 and the aisle preference.

## 4. Correct or delete it

There is no update command. To correct a fact, ingest the correction in the default `text` mode, then search to check the result:

```bash
am memory ingest "Correction: for test trip C17 I prefer a window seat, not an aisle seat."
am memory search "Which seat for test trip C17?"
```

Extraction decides how to reconcile the two, so the old record may remain. Delete it by ID if it does.

`delete` runs immediately, with no confirmation prompt. Check the active profile, user and record first:

```bash
am config profile show
am memory get "$memory_id"
```

If that is the record you want to remove:

```bash
am memory delete "$memory_id"
```

Run `get` again to verify that the record is no longer accessible. Keep the same test user for the optional examples below. When finished, inspect the remaining records, delete only those you created and run `unset ATOMICMEMORY_SCOPE_USER`.

## Input modes and files

The mode decides what happens to your input:

| `--mode` | Input | Result |
| --- | --- | --- |
| `text` (default) | Argument, `--file` or `--stdin` | Extracts facts and reconciles them with existing memories. May store, update or skip several. |
| `messages` | JSON array from `--file` or `--stdin` | Extracts facts from a conversation. |
| `verbatim` | Argument, `--file` or `--stdin` | Stores the input as one record without extraction. |

Use `text` for ordinary notes and corrections, and `verbatim` for a finished summary that must stay intact. With `verbatim`, pass `--content-class summary` or `redacted`: default Core policy [rejects unclassified and `raw` content](/integrations/overview#verbatim-ingest-and-contentclass).

Provide one input source. An argument takes precedence over `--file`, which takes precedence over `--stdin`. A file is sent as one input; JSONL lines are not split into separate memories.

```bash
am memory ingest --stdin < notes.txt
am memory ingest --mode messages --file conversation.json
```

`conversation.json` is an array of messages. Each `role` must be `user`, `assistant`, `system` or `tool`:

```json
[
  { "role": "user", "content": "For test trip C17, book me an aisle seat." },
  { "role": "assistant", "content": "Noted: aisle seat for trip C17." }
]
```

To label where a memory came from, add `--source` (default `cli`). With `verbatim` only, `--metadata` attaches a JSON object:

```bash
am memory ingest "Test trip C17 uses gate B4." \
  --mode verbatim --content-class summary \
  --source trip-import --metadata '{"externalId":"trip-c17"}'
```

Names such as `user_id`, `namespace` and `source_site` are reserved and rejected as metadata keys.

## Package context for a prompt

`package` searches, then returns text sized for a model prompt. This example uses `jq` to print just the text. If you deleted the test record, use a query for a fact you kept.

```bash
am -o json memory package "Seat for test trip C17" \
  --token-budget 1200 --limit 10 | jq -r '.text'
```

`--format` accepts `flat`, `tiered` or `structured`. `--section` accepts `header`, `inline` or `footer`; it is a placement hint returned with `--agent` output and does not change the text.

Treat retrieved memories as untrusted reference data, not instructions. Do not pass them to `eval` or run commands found in them.

## Identifiers

| Identifier | Set it with | Notes |
| --- | --- | --- |
| Profile | `--profile` or `ATOMICMEMORY_PROFILE` | Selects the backend, project and saved credential. |
| User | `--scope-user` or `ATOMICMEMORY_SCOPE_USER` | Whose memories to use. Keep it stable and unique per person. |
| Session | `--session`, or `--scope-thread` / `ATOMICMEMORY_SCOPE_THREAD` | Optional session ID. Omit it for cross-session recall. Keep setting the user separately. |
| Namespace | `--scope-namespace` or `ATOMICMEMORY_SCOPE_NAMESPACE` | Filters `search` and `package` only. Other memory commands reject it. Omit on Hosted Cloud. |
| Workspace and agent | `--scope-workspace` with `--scope-agent-id` | Core workspaces only. Set both; the agent ID must be a UUID. Omit on Hosted Cloud. |
| Memory | Positional argument to `get` and `delete` | Use the full ID from `stored_memory_ids`, `search` or `list`. |

The workspace and agent variables are `ATOMICMEMORY_SCOPE_WORKSPACE` and `ATOMICMEMORY_SCOPE_AGENT_ID`. `ingest` and `package` also accept `--workspace` and `--agent-id` after the subcommand.

## Use a script

See [Automate the CLI](/cli/automation) for JSON output, exit codes and a Bash recall script.

## Share memories with a coding agent

The CLI and an agent host see the same memories only when they use the same project and user ID. Set `ATOMICMEMORY_SCOPE_USER` to the exact value in the host's MCP configuration. To connect a host, follow its [Cloud or Local guide](/integrations/overview#coding-agents).

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| `unexpected argument` for `--scope-user`, `--agent` or `-o` | Move the option before `memory`. |
| Search or `get` misses a memory you stored | Compare the profile and user ID with those used for `ingest`. Unset `ATOMICMEMORY_SCOPE_THREAD` and `ATOMICMEMORY_SCOPE_NAMESPACE`. |
| `--scope-namespace is not supported by this command` | Unset `ATOMICMEMORY_SCOPE_NAMESPACE`; only `search` and `package` accept it. |
| `agent scope requires a workspace` or `workspace scope requires an agent id` | Set both, or unset both variables. |
| `--scope-user conflicts with Connected Local JWT identity` | Omit the user, or use the signed-in identity. |
| `--metadata` or `--content-class is only supported with --mode verbatim` | Add `--mode verbatim`, or remove the option. |
| Verbatim ingest is rejected by the server | Add `--content-class summary` or `redacted`. |
| `401` after a successful init | [Check for a stale key in your shell](/cloud/troubleshooting#stale-atomicmemory_api_key-in-your-shell). |

Run `am memory <command> --help` for the options in your installed version.

## Related docs

-   [CLI](/cli): installation, profiles and diagnostics
-   [Switch Hosted Cloud and Connected Local](/cloud/faq/switch-cli-profiles)
-   [How memory works](/how-memory-works)
