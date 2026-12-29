# Automate the CLI

After [saving your first memory](/cli), use the same commands from Bash. Install `jq` for the examples. Check `am config profile list`, then set the profile name and user ID for your test project in this shell:

```bash
export ATOMICMEMORY_PROFILE=cloud
export ATOMICMEMORY_SCOPE_USER=user_001
am config profile show
```

Replace `cloud` and `user_001` with the values you used before. Start with a read. An empty array means the query returned no matches.

```bash
am -o json memory search "Which seat for trip K72?" | jq '.memories'
```

## Track a write by ID

Use a disposable project. The following example saves one summary without extracting facts. Keep the ID for [inspection and cleanup](/cli/memory).

```bash
result="$(am -o json memory ingest \
  "For test trip C17 I prefer an aisle seat." \
  --mode verbatim --content-class summary)"
memory_id="$(jq -er '.stored_memory_ids[0]' <<<"$result")"
echo "$memory_id"
```

## Handle search results and errors

Use `--agent` for a stable JSON envelope. Read results from `data`:

```json
{
  "status": "success",
  "command": "memory search",
  "duration_ms": 184,
  "profile": "cloud",
  "count": 1,
  "data": {
    "count": 1,
    "memories": [
      { "id": "<memory-id>", "content": "For test trip C17 I prefer an aisle seat." }
    ]
  },
  "scope": { "user": "user_001" }
}
```

This example is shortened. `profile` shows the value of `--profile` or `ATOMICMEMORY_PROFILE`, and `default` when neither is set. It does not confirm which saved profile was used.

Use `-o json` for the data alone. Avoid `--quiet` when you need the output.

Command failures can return `status: "error"` and an `error` object on stdout. Argument parsing can fail before an envelope is written. Save this as `recall.sh`, set the two variables below and run `bash recall.sh "seat"`.

```bash
#!/usr/bin/env bash
set -euo pipefail

: "${ATOMICMEMORY_PROFILE:?set the profile name}"
: "${ATOMICMEMORY_SCOPE_USER:?set a stable user ID}"

query="${1:?usage: recall.sh <query>}"

if result="$(am --agent memory search "$query" --limit 5)"; then
  jq -r '.data.memories[] | [.id, .content] | @tsv' <<<"$result"
else
  code=$?
  if [[ -n "$result" ]]; then
    jq -r '"\(.error.code): \(.error.message)"' <<<"$result" >&2
  fi
  exit "$code"
fi
```

| Exit code | Meaning |
| --- | --- |
| `0` | Success, including a search with no matches |
| `1` | General error |
| `2` | Authentication failure, or invalid command arguments |
| `3` | Network failure or timeout |
| `4` | Error response from the server |

For unattended jobs:

-   **Set the profile and user in the job.** Do not depend on a saved default that someone can change.
-   **Keep the key out of the script.** An init-managed profile uses its saved key. Otherwise have your secret manager supply `ATOMICMEMORY_API_KEY`; see [CLI auth modes](/cloud/authentication#cli-auth-modes).
-   **Do not retry `ingest` blindly.** After a timeout the write may have succeeded. Search for the fact first.
-   **Do not treat `count: 0` from `ingest` as a failure.** It counts newly stored memories. Check `memories_updated` and `memories_skipped` in `data`.
-   **Delete only IDs you recorded** from `stored_memory_ids`. An ID in `updated_memory_ids` can belong to a memory that existed before your job.
-   **Opt out of telemetry** with `--no-telemetry` or `AM_TELEMETRY=0`.
