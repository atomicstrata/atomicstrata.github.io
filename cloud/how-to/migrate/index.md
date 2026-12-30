# Migrate to Atomic Memory

Already running a **Local** project? `am migrate export` and `am migrate import` move its memories into a **Cloud** project, so you can keep working against the same data from a managed, shared endpoint instead of your own Core.

## Prerequisites

-   Your workspace is on **Basic** or higher. Cloud import requires Basic or higher — Open Source doesn't unlock an Atomic Memory project to import into. See [Plans & Billing](/cloud/how-to/billing).
-   Your Connected Local profile is active (`am config profile show`) and Core is running (`am init --local` completed — see the [Open Source Quickstart](/open-source/quickstart)). `am migrate export` reads directly from your live Core and creates the JSONL transfer file at export time — it's not a backup file you maintain yourself ahead of time.
-   A **Cloud** project already exists to import into — create one from the [Quickstart](/quickstart) if you haven't yet.

## Export from your Local project

```bash
export_dir="$(mktemp -d ./am-export.XXXXXXXX)" &&
  (umask 077 && am migrate export --project "<local-project-slug>" --out "$export_dir/memories.jsonl")
```

Each export reads **one user's memories**. It uses your linked Connected Local identity, or `default` without a linked session. A Cloud-issued JWT can only export its own user's memories. With a Core API key, use `--user-id <id>` to select another user you're authorized to migrate.

The command writes a local JSONL file — one manifest line (export time, project slug, record count) followed by one record per memory, each carrying its original content, scope, and a checksum. By default the file is written to `./migrate-<local-project-slug>.jsonl` in your current directory. The example creates a private directory for each export. Stay in the same shell and directory for the next steps. If export fails, stop. Keep the files private and check the manifest count before importing. Run `am migrate export --help` for the full flag list.

## Import into your Cloud project

Before importing, check the destination user in a private terminal. In `am` 0.5.0, a Local session ID can appear as `scope.user`, which takes precedence over `user_id` on import. Replace the example ID with the same user ID you want on both sides. This `jq` check reads the whole file and verifies the count and both IDs without printing memory content:

```bash
jq -Rse --arg expected 'user_001' '
  try (
    rtrimstr("\n") | split("\n") | map(fromjson) |
    .[0].type == "manifest" and
    .[0].record_count == (length - 1) and length > 1 and
    all(.[1:][]; .user_id == $expected and
      (.scope.user == null or .scope.user == $expected))
  ) catch false
' "${export_dir:?}/memories.jsonl"
```

Proceed only if the command succeeds and prints `true`. Otherwise stop and keep the original export intact.

```bash
am migrate import --file "${export_dir:?}/memories.jsonl" --target-project "<cloud-project-slug>"
```

This reads the exported JSONL file and sends its records to your Atomic Memory project, where each one is written into that project's memory store with its original content intact — it isn't re-summarized or re-extracted on the way in. The command reports how many records were imported, skipped, and failed. Confirm `failed` is zero even if the command exits successfully. `--mode merge` is the default and the only mode the current CLI supports (`--mode replace-scope` is rejected). Run `am migrate import --help` for the full flag list.

## What actually moves

Migration is **memory-only**. It moves the reconciled memories themselves — not the mutation and retrieval trace history that produced them. Your Cloud project starts a fresh trace history from the moment you begin sending it traffic; your Local project's trace history isn't copied or affected.

## Safe to re-run

`am migrate import` tracks which of a Cloud project's memories came from which imported record. If you run it again against the **same** Cloud project — with the same export file, a re-exported one, or after a prior run was interrupted — records that already landed are skipped rather than duplicated; only new or previously failed records are added. That makes a retry safe by default: re-running the same import against the same target project won't create duplicate memories.

If you're unsure whether an interrupted run finished, the safest sequence is still to check before assuming: open your Cloud project's **Memories** page (or run `am memory search`/`am memory list` against it) to see what already landed, then retry the import — the skip behavior above means retrying doesn't cost you anything even if the first attempt fully succeeded.

## Verify in the console

Open your Cloud project in the console under **Memories** and confirm the migrated claims are there. Cross-check a few against your Local project's Memories page (or `am memory search`) to confirm the content matches. Because trace history doesn't migrate, don't expect to see historical Local traces under the Cloud project's **Traces** — only new activity against the Cloud project appears there going forward.

## Related docs

-   [Quickstart](/quickstart) — create the managed project you're migrating into
-   [Atomic Memory CLI](/cli) — full command reference, including migration
-   [Project Settings](/cloud/how-to/settings) — where a Cloud project's own data export lives
-   [Troubleshooting](/cloud/troubleshooting) — Core and Cloud connection problems
-   [Migrate from Mem0 to Atomic Memory](/cloud/how-to/migrate-from-mem0), copy memories from Mem0 Platform with a migration script
