# Migrate from Mem0 to Atomic Memory

Still deciding whether to switch? [Compare Atomic Memory and Mem0](https://www.atomicstrata.ai/compare/mem0-alternative/) on hosting, APIs and how each handles changes to a saved fact.

Moving an application from Mem0 Platform to Atomic Memory has two parts: copy the memories you already have, then switch your application code to the Atomic Memory SDK. A migration script handles the first part. It reads every memory for the Mem0 users you choose and writes each one to your Atomic Memory project under the same user id, so every end user keeps their own memory partition.

In Atomic Memory, writes in `messages` or `text` mode are reconciled against what is already stored, and every decision is recorded as a trace you can inspect in the console. The migration script does not reconcile by default: it writes each Mem0 memory verbatim, and reconciles only with `--reconcile` (see [Verbatim or reconcile](#verbatim-or-reconcile)).

## Prerequisites

-   Python 3.10 or later.
-   A Mem0 Platform API key for the project you are moving away from.
-   An Atomic Memory project and an API key for it (`amc_...`). Create the key on the **API Keys** page or with `am key create <name>`. See [Managing API Keys](/cloud/how-to/api-keys).
-   The Mem0 user ids to move, or `--all-users` to move every memory the Mem0 key can read.

## Quick migration

The supported path is [`migrate_mem0.py`](/scripts/mem0/migrate_mem0.py), a single file Python script with tests. It paginates through Mem0, retries rate limits and failed reads, never sends a write twice on its own, and keeps a checkpoint so a second run skips what already landed. Install the package versions the script is tested with:

```bash
pip install mem0ai==2.2.1 atomicmemory==1.1.4
curl -fO https://docs.atomicstrata.ai/scripts/mem0/migrate_mem0.py

export MEM0_API_KEY="<your-mem0-key>"
export ATOMICMEMORY_API_KEY="amc_..."

python migrate_mem0.py --all-users --dry-run   # read only, prints counts per user
python migrate_mem0.py --all-users             # copy every user's memories
```

## Step by step

### 1. Set your keys

The script reads both keys from the environment and never prints them.

```bash
export MEM0_API_KEY="<your-mem0-key>"
export ATOMICMEMORY_API_KEY="amc_..."
```

`--dry-run` and `--export-only` only read from Mem0, so they need just `MEM0_API_KEY`. `--resolve` only reads from Atomic Memory, so it needs just `ATOMICMEMORY_API_KEY`.

### 2. Install the packages and download the script

```bash
pip install mem0ai==2.2.1 atomicmemory==1.1.4
curl -fO https://docs.atomicstrata.ai/scripts/mem0/migrate_mem0.py
python migrate_mem0.py --help
```

These are the versions the script is tested with. With other versions it still runs, but prints a warning at startup; check the results with a dry run.

The `mem0ai` package writes a small config file under `~/.mem0` (set `MEM0_DIR` to use another directory) and sends telemetry unless you set `MEM0_TELEMETRY=false`.

### 3. Do a dry run

Pick users with `--user-id` (repeat it for several users) or take every Mem0 memory with `--all-users`. A dry run reads all pages from Mem0 and reports what a real run would do, without writing anything:

```bash
python migrate_mem0.py --user-id alice --user-id bob --dry-run
```

```text
Dry run, nothing was written.
user_id                                      read    empty  migrated  unresolved  to migrate
alice                                         212        1         0           0         211
bob                                            38        0         0           0          38
```

`empty` counts Mem0 memories with no text, which are skipped. `migrated` counts memories the checkpoint already lists from an earlier run. `unresolved` counts earlier writes whose outcome is not known yet (see [Unresolved writes](#unresolved-writes)); a normal run does not send them again.

A dry run never creates or changes the checkpoint. If a checkpoint already exists, the dry run checks that it belongs to the same migration, as a real run does (see [Safe to re-run](#safe-to-re-run)). Without `ATOMICMEMORY_API_KEY` it checks everything except the Atomic Memory project and says that the project was not verified.

With `--all-users`, the script does not depend on the Mem0 users listing. It reads every memory the key can see with one paginated query (the filter `{"OR": [{"user_id": "*"}, {"agent_id": "*"}, {"app_id": "*"}, {"run_id": "*"}]}`) and groups the results by `user_id`. Memories that have no `user_id`, for example ones stored only under an agent, app or run, get their own row:

```bash
python migrate_mem0.py --all-users --dry-run
```

```text
Dry run, nothing was written.
user_id                                      read    empty  migrated  unresolved  to migrate
alice                                          12        0         0           0          12
bob                                             8        0         0           0           8
playground-ai-companion-7168c792               16        0         0           0          16
(no user_id)                                   18        0         0           0           0  (skipped, see --assign-user-id)
```

They are skipped by default and the script prints a warning with their count. To migrate them too, pass `--assign-user-id ID`: they are written under that one Atomic Memory user scope, with their Mem0 `agent_id`, `app_id` and run id kept in metadata.

The script also compares the number of memories it read with the `count` Mem0 reports for the same query. If they differ, it prints a warning and exits with `1`.

To keep a raw copy of the Mem0 data before you migrate, write it to a JSONL file. This also sends nothing to Atomic Memory:

```bash
python migrate_mem0.py --all-users --export-only mem0-export.jsonl
```

The script writes the export to `mem0-export.jsonl.partial` and renames it to `mem0-export.jsonl` only after a complete read: no read errors, no interruption, and the number of memories read matches the count Mem0 reported. Otherwise it leaves the `.partial` file in place, says that the export is incomplete, and exits with `1`. It refuses to start if `mem0-export.jsonl` or `mem0-export.jsonl.partial` already exists, so an earlier backup is never overwritten. See [Sensitive files](#sensitive-files).

### 4. Run the migration

```bash
python migrate_mem0.py --user-id alice --user-id bob
```

Progress goes to stderr: each page read and a running count of writes. The run ends with a summary on stdout:

```text
Summary: users 2, read 250, migrated 249, skipped 1 (already migrated 0, awaiting --resolve 0, empty 1, no user_id 0), failed 0, users with read errors 0, incomplete reads 0, unresolved 0 (pending 0, unknown 0)
```

`users` counts Atomic Memory user scopes, including the scope given with `--assign-user-id`. `unresolved` counts the writes in the checkpoint whose outcome is not known yet, from this run and earlier ones. They are never counted as migrated. See [Unresolved writes](#unresolved-writes).

Before it reads anything, the script checks which Atomic Memory project the key belongs to and logs the project id and org id it is writing to. If the key is rejected or the API cannot be reached, it stops with exit code `2`.

| Exit code | Meaning |
| --- | --- |
| `0` | Every memory was written or skipped. Memories with no `user_id` skipped by default count as skipped. |
| `1` | A read or write failed, the number of memories read differs from the count Mem0 reported, or an export is incomplete. Run the same command again to retry. |
| `2` | Invalid arguments, missing configuration, an Atomic Memory project that could not be verified, or a checkpoint that belongs to a different migration, is damaged, or is in use by another run. Nothing was read or written. |
| `3` | No failures, but the checkpoint holds unresolved writes. Run `--resolve`. |
| `130` | Interrupted. Run the same command again to continue from the checkpoint. |

When a run has failures and unresolved writes, the exit code is `1`. Failed memories are not added to the checkpoint, so running the same command again retries only those.

| Option | What it does |
| --- | --- |
| `--user-id ID` | Mem0 user to migrate. Repeat for several users. |
| `--all-users` | Read every memory the Mem0 key can see and migrate it under its Mem0 `user_id`. Memories with no `user_id` are counted and skipped. |
| `--assign-user-id ID` | With `--all-users`, migrate memories that have no Mem0 `user_id` under this Atomic Memory user scope. |
| `--dry-run` | Read and report counts per user. Writes nothing and never creates or changes the checkpoint, but checks that an existing checkpoint belongs to this migration. |
| `--export-only FILE` | Write every Mem0 memory read, including those with no `user_id`, to a new JSONL file with owner only permissions. Writes nothing to Atomic Memory. Refuses an existing `FILE` or `FILE.partial`. |
| `--resolve` | Look up the unresolved writes in the checkpoint in Atomic Memory and mark the ones whose Mem0 id is found in metadata as migrated. Reports memories with identical text but no Mem0 id as candidates only. Needs only `ATOMICMEMORY_API_KEY`. See [Unresolved writes](#unresolved-writes). |
| `--confirm MEM0_ID=ATOMIC_MEMORY_ID` | With `--resolve`, mark one unresolved write as migrated to an existing Atomic Memory memory, after checks. Repeat for several writes. |
| `--retry-unresolved` | On a migration run, do the `--resolve` lookup first, then send again the unresolved writes that are still not found and have no candidate. A duplicate is possible. |
| `--retry-with-candidates` | With `--retry-unresolved`, also send again the writes that have candidates, when you are sure those are different memories. A duplicate is possible. |
| `--reconcile` | Send memories as text so extraction and reconciliation run. See [Verbatim or reconcile](#verbatim-or-reconcile). |
| `--include-expired` | Also copy Mem0 memories past their expiration date. |
| `--api-url URL` | Atomic Memory API URL. Defaults to `$ATOMICMEMORY_API_URL`, then `https://api.atomicstrata.ai`. |
| `--mem0-host URL` | Mem0 API host, if you do not use the `mem0ai` default. |
| `--checkpoint FILE` | Checkpoint file for this migration. Defaults to `./mem0-migration-checkpoint.jsonl`. Use a new path for a different migration. |
| `--page-size N` | Mem0 page size, 1 to 200. Defaults to 100. |
| `--max-retries N` | Retries per read on rate limits, timeouts and server errors, and per write on rate limits and connections that could not be opened. Defaults to 5. A write whose outcome is unknown is never retried. |
| `--quiet` | Print only warnings, errors and the summary. |

### 5. Verify in the console

Open your project's [Memories](/cloud/how-to/what-is-memories) page and filter by user scope. Each migrated memory appears under the same user id it had in Mem0. Compare the count with the `to migrate` column from the dry run, and open a few memories to check the text.

From code, count each user's memories with `list` and compare the result with the dry run. `list` needs a user scope, so count one user at a time. If these users had no memories in the project before, each count equals the `to migrate` number from the dry run. Then run one search for a user with a specific query, such as a phrase from one of their memories. A generic one word query can return no results even when the memories are there.

```python
import os

from atomicmemory import MemoryClient

memory = MemoryClient(providers={"atomicmemory": {
    "api_url": "https://api.atomicstrata.ai",
    "api_key": os.environ["ATOMICMEMORY_API_KEY"],
}})
memory.initialize()

def count_memories(user_id):
    total, cursor = 0, None
    while True:
        page = memory.list({"scope": {"user": user_id}, "limit": 100, "cursor": cursor})
        total += len(page.memories)
        cursor = page.cursor
        if cursor is None:
            return total

for user_id in ["alice", "bob"]:
    print(user_id, count_memories(user_id))

page = memory.search({"query": "window seat on long flights", "scope": {"user": "alice"}})
for result in page.results:
    print(result.score, result.memory.content)
```

`list` and `get` do not return the Mem0 ids. To map each Mem0 id to its Atomic Memory id, use the checkpoint file. See [Where to find the Mem0 ids](#where-to-find-the-mem0-ids).

### 6. Update your application code

Replace each Mem0 call with its Atomic Memory equivalent from the [API mapping](#api-mapping). The main change is identity: instead of passing `user_id` to each call, you pass a scope.

```python
import os

# Before: Mem0
from mem0 import MemoryClient

client = MemoryClient(api_key=os.environ["MEM0_API_KEY"])
client.add(messages, user_id="alice")
hits = client.search("seat preference", filters={"user_id": "alice"})

# After: Atomic Memory
from atomicmemory import MemoryClient

memory = MemoryClient(providers={"atomicmemory": {
    "api_url": "https://api.atomicstrata.ai",
    "api_key": os.environ["ATOMICMEMORY_API_KEY"],
}})
memory.initialize()
memory.ingest({"mode": "messages", "messages": messages, "scope": {"user": "alice"}})
page = memory.search({"query": "seat preference", "scope": {"user": "alice"}})
```

New conversations go through `ingest` in `messages` or `text` mode, where Atomic Memory extracts facts and reconciles them with the migrated memories.

## Verbatim or reconcile

By default the script writes each Mem0 memory verbatim. Pass `--reconcile` to send each one as text instead.

|  | Verbatim (default) | Reconcile (`--reconcile`) |
| --- | --- | --- |
| What is sent | Each Mem0 memory's text with leading and trailing whitespace trimmed and otherwise unchanged, stored without extraction, content class `summary` | Each Mem0 memory's text, trimmed the same way, for extraction |
| Memories created | Exactly one per Mem0 memory | Zero, one or several per Mem0 memory |
| Mem0 ids, timestamps, categories, metadata | Stored with each memory as metadata (see [Where to find the Mem0 ids](#where-to-find-the-mem0-ids)) | Not kept (metadata is accepted on verbatim writes only) |
| Overlaps and contradictions | Copied as they are | Merged, updated or superseded by reconciliation |
| Run time | Faster, no extraction step | Slower, extraction runs for every memory |

Verbatim is the predictable choice: counts match, the text is not rewritten beyond trimming whitespace at both ends, and every memory can be traced back to its Mem0 id through the checkpoint file and the metadata stored with it. Choose reconcile when your Mem0 data holds many overlapping or outdated memories and you want Atomic Memory to consolidate them during the move.

## API mapping

The Atomic Memory column uses the Python SDK (`atomicmemory`). The TypeScript SDK (`@atomicmemory/sdk`) has the same methods and request shapes, with camelCase option names such as `apiUrl` and `contentClass`.

| Operation | Mem0 (`mem0ai`) | Atomic Memory (`atomicmemory`) |
| --- | --- | --- |
| Initialize | `MemoryClient(api_key=...)` | `MemoryClient(providers={"atomicmemory": {"api_url": ..., "api_key": ...}})`, then `initialize()` |
| Identify a user | `user_id="alice"` on `add`, `filters={"user_id": "alice"}` on `search` and `get_all` | `"scope": {"user": "alice"}` on every call |
| Add | `client.add(messages, user_id="alice")` | `memory.ingest({"mode": "messages", "messages": messages, "scope": {"user": "alice"}})` |
| Search | `client.search(query, filters={"user_id": "alice"})` | `memory.search({"query": query, "scope": {"user": "alice"}})` |
| List all | `client.get_all(filters={"user_id": "alice"}, page=1, page_size=100)` | `memory.list({"scope": {"user": "alice"}, "limit": 100, "cursor": cursor})`, next page from `page.cursor` |
| Get one | `client.get(memory_id)` | `memory.get({"id": memory_id, "scope": {"user": "alice"}})`, returns `None` if not found |
| Update | `client.update(memory_id, text="...")` | No in-place update (`capabilities().extensions.update` is `False`). Ingest the new information and let reconciliation update or supersede the old memory, or delete and ingest again. |
| Delete | `client.delete(memory_id)` | `memory.delete({"id": memory_id, "scope": {"user": "alice"}})` |

## What moves and what does not

The script moves, for each Mem0 user you select (with `--all-users`, every user that has memories):

-   The text of every memory, including all pages of results, with leading and trailing whitespace trimmed.
-   The user partition: the Mem0 `user_id` becomes `scope.user`.
-   In verbatim mode, these Mem0 fields, stored in each memory's metadata: `mem0_id`, `mem0_user_id`, `mem0_agent_id`, `mem0_app_id`, `mem0_run_id`, `mem0_created_at`, `mem0_updated_at`, `mem0_expiration_date`, `mem0_categories`, `mem0_metadata` (your original Mem0 metadata, nested), `mem0_replaced_by` and `mem0_synthesized`, plus `migrated_from: "mem0"` and `externalId: "mem0:<id>"`. Fields that are empty in Mem0 are left out. Mem0 `structured_attributes` (date parts such as `year`, `month` and `day_of_week`) are not copied. To read these fields back, see [Where to find the Mem0 ids](#where-to-find-the-mem0-ids).

It does not move:

-   **Agent, app and run scoping.** Mem0 `agent_id`, `app_id` and `run_id` are kept as metadata only. They do not become Atomic Memory scopes, so search for a migrated user returns all of that user's memories.
-   **Memories without a user id, by default.** Each Atomic Memory memory needs a user scope. With `--all-users`, memories stored in Mem0 only under an agent, app or run are read, counted in the dry run table and the summary, and skipped with a warning. Pass `--assign-user-id ID` to migrate them under that user scope instead. `--export-only` always includes them. With `--user-id`, only that user's memories are read.
-   **Expired memories**, unless you pass `--include-expired`. Their expiration date is copied to metadata, but Atomic Memory does not expire them.
-   **Original timestamps as memory timestamps.** Each migrated memory is created at migration time. The Mem0 timestamps are kept in metadata.
-   **Mem0 history, embeddings and project settings.** Per-memory history, vectors, custom categories, instructions and webhooks stay in Mem0. Atomic Memory computes its own embeddings, and its trace history starts with the migration.
-   **Very large Mem0 metadata.** Atomic Memory accepts up to 32 KB of metadata per memory. If a memory's metadata is larger, the script drops `mem0_metadata` for that memory, sets `mem0_metadata_dropped: true` and prints a warning.

The script reads from Mem0 Platform through the `mem0ai` `MemoryClient`. It does not read a self-hosted Mem0 `Memory` instance directly.

### Where to find the Mem0 ids

In verbatim mode, the Mem0 fields above are stored with each memory in Atomic Memory. The `list` and `get` methods of the current SDKs do not return them: in the memories they return, `metadata` holds only `importance` and `episode_id` in the Python SDK (`atomicmemory`), and only `importance` and `episodeId` in the TypeScript SDK (`@atomicmemory/sdk`).

To map Mem0 ids to Atomic Memory ids, use the checkpoint file. After a header line, each line records one state of one Mem0 memory: `mem0_id`, the Atomic Memory `user_id`, `status`, `atomic_memory_ids` (the ids of the memories it produced) and `content_sha256`, a hash of the text that was sent. The text itself is not stored. The last line for a Mem0 id holds its current state. Every write first gets a `sending` line, then a line with its outcome: `migrated`, `pending`, `unknown` or `failed`. Memories whose last status is `sending`, `pending` or `unknown` have no Atomic Memory id in the checkpoint yet. Keep the checkpoint file after the migration if you need this mapping, and treat it as sensitive (see [Sensitive files](#sensitive-files)).

## Safe to re-run

The outcome of every write is appended to the checkpoint file (`./mem0-migration-checkpoint.jsonl` by default, or `--checkpoint FILE`) with its Mem0 id. Memories recorded as `migrated` are skipped on the next run. That makes it safe to:

-   resume after an interrupted run, including Ctrl+C,
-   retry after failures, which are never added to the checkpoint,
-   run again later to pick up memories added to Mem0 since the first run.

If a run is interrupted while it writes a line, the next run removes the incomplete last line before it writes anything; nothing is lost, because each write is recorded before it is sent (see [Unresolved writes](#unresolved-writes)). A damaged line anywhere else makes the script stop with exit code `2` and name the line. Only one run that writes can use a checkpoint at a time: a second one stops with exit code `2` before it reads or writes anything. A dry run reads the checkpoint without changing it.

The checkpoint is what prevents duplicates, so keep the file until the migration is finished and run the script from the same directory (or pass the same `--checkpoint`). Deleting it and running again sends every memory a second time.

### One checkpoint per migration

The first line of the checkpoint binds it to one migration:

-   the Mem0 host, and the Mem0 organization and project the key belongs to,
-   the Atomic Memory API URL, and the project id and org id the `ATOMICMEMORY_API_KEY` belongs to,
-   the mode (verbatim or `--reconcile`),
-   the `--assign-user-id` value used with `--all-users`.

No API key, and nothing derived from one, is written to the file.

Every run compares these with the header before it reads from Mem0 or writes anything. If one differs, for example because the key now belongs to another project, the script exits with `2` and names the setting, its value in the checkpoint and its value for this run. Rerun with the original settings, or pass a new `--checkpoint` path to start a different migration. A new checkpoint against a project that already holds these memories writes them again.

`--assign-user-id` can be added once: a checkpoint written by runs without it accepts a first `--all-users --assign-user-id ID` run and records the value. After that, `--all-users` runs must pass the same value. Runs with `--user-id` are not affected by it.

A checkpoint written by an earlier version of this script has no header. The script refuses it, because the project it was written to cannot be verified. Keep it as the record of that migration and pass a new `--checkpoint` path.

Each verbatim write also sets `externalId` to `mem0:<id>` in metadata. Open Source Core can use `externalId` as an extra guard against storing the same verbatim write twice. The script does not depend on it: the checkpoint and the handling of write outcomes below are what prevent duplicates.

### Retries

Reads from Mem0 and Atomic Memory are retried with backoff on rate limits (HTTP 429), timeouts and server errors, honoring `Retry-After` when the server sends it. A write is retried only when it was certainly not accepted: on HTTP 429, or when the connection to Atomic Memory could not be opened. Other client errors (HTTP 4xx) count as failed, and the run continues.

### Unresolved writes

Before every write, the script appends a `sending` line for that memory to the checkpoint and flushes it to disk. Only then does it send the request. When the answer comes back, it records the outcome. Some writes end without a final answer:

-   `pending`: Atomic Memory accepted the write (HTTP 202) but has no final result yet.
-   `unknown`: the request was sent, then a timeout, a dropped connection, a server error (HTTP 5xx) or an interruption ended it. Atomic Memory may or may not have stored the memory.
-   A `sending` line with no outcome after it: the process ended (for example it was killed, or the machine lost power) while the request may have been in flight. The summary counts these as `unknown`.

The script keeps all three as unresolved. It never counts them as migrated and never sends them again on its own. On an `unknown` outcome it also stops the run at once, so no further writes are sent. While the checkpoint holds unresolved writes, every run ends with exit code `3` (or `1` if something also failed) and a note that points to `--resolve`. A write that was certainly not accepted (HTTP 4xx other than 429, or a rate limit or refused connection after the retries are used up) is recorded as `failed` and sent again by the next run.

To check them, run `--resolve` with the same `--api-url`, `--checkpoint` and mode flag. It needs only `ATOMICMEMORY_API_KEY`:

```bash
python migrate_mem0.py --resolve
```

For each unresolved write, `--resolve` lists the memories in that user scope in Atomic Memory, all pages, and looks for the Mem0 id in their metadata (`mem0_id` or `externalId`). Only that match is recorded as `migrated`, with its Atomic Memory id. No match leaves the write unresolved: a pending or timed out write can still land later, so absence is not proof that it failed.

A memory with the same text and no Mem0 id in its metadata is not proof either, because identical text can predate this migration. `--resolve` prints such memories as candidates, with their Atomic Memory ids, and leaves the write unresolved. If you have checked that a candidate is this write, confirm it:

```bash
python migrate_mem0.py --resolve --confirm <mem0-id>=<atomic-memory-id>
```

`--confirm` can be repeated. Each pair is checked first: the Mem0 id must be unresolved in this checkpoint, the Atomic Memory id must exist in that memory's user scope and must not already belong to another Mem0 memory in the checkpoint, and its text must match the text that was sent. A pair that fails a check is refused and leaves the exit code at `1`; the other pairs still count. The checkpoint records confirmed pairs with `resolved_by: "operator"`.

In reconcile mode Atomic Memory stores extracted text and no Mem0 metadata, so `--resolve` cannot confirm those writes by lookup. Check them on the Memories page and confirm the ones you find with `--confirm`; in this mode the text check is skipped.

When you have checked that the remaining writes did not land, for example on the Memories page, send them again with `--retry-unresolved` on a normal migration run. It does the `--resolve` lookup first and sends only the writes that have no match and no candidate. A write with a candidate is not sent again: confirm the candidate with `--confirm`, or, if you are sure the candidate is a different memory, add `--retry-with-candidates` to send those writes too. If one of the earlier writes lands later anyway, that memory exists twice.

## Sensitive files

The export file holds the text of your Mem0 memories. The checkpoint holds Mem0 ids, user ids and hashes of the text. The script creates both with owner only permissions (`600`), and restricts an existing checkpoint the same way when it writes to it. Keep both files out of version control, and delete them once you have verified the migration. On Windows, these permission bits are not enforced the same way; store the files in a folder only you can read.

## Self-hosted Open Source Core

The script also works against your own Open Source Core. Point `--api-url` at it and use a Core API key. With the `am` CLI, `am connect env --for clients --show-secrets` prints it as `CORE_API_KEY` (without `--for clients`, the command prints the Core to Cloud sync credentials instead):

```bash
export ATOMICMEMORY_API_KEY="<your-core-api-key>"
python migrate_mem0.py --all-users --api-url http://localhost:17350
```

Verbatim writes are stamped with content class `summary`, so they are accepted when Core runs with its default raw content policy.

The script identifies the destination project with `GET /v1/whoami`. If the API answers that request with 404, as a self-hosted Core or an older deployment can, the script prints a warning and binds the checkpoint to the API URL only.

## Related docs

-   [Managing API Keys](/cloud/how-to/api-keys), create the `amc_...` key the script writes with
-   [Per-user personalization with scopes](/cloud/use-cases/per-user-personalization), how `scope.user` keeps each end user's memory separate
-   [Python SDK](/sdk/python), the client the script uses
-   [Using the Mem0 backend](/sdk/guides/mem0-backend), call Mem0 through the Atomic Memory SDK while you transition
-   [Swapping backends](/sdk/guides/swapping-backends), move memories between any two SDK providers
-   [Migrate to Atomic Memory](/cloud/how-to/migrate), move a Connected Local project into Atomic Memory
