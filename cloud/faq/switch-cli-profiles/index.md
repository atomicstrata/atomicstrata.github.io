# Switch between Hosted Cloud and Connected Local

Yes — you can keep **both** configured on one machine and switch which profile is the default. This FAQ covers the common switch questions after `am init` / `am init --local`.

Verify your CLI

These commands match the cloud-first CLI (`am init` → Hosted Cloud, `am init --local` → Connected Local). Check your binary first:

```bash
am --version
am init --help
```

If `am init --help` does not list standalone `--local` / `--cloud`, see the [CLI installation instructions](/cli#install) to update your binary.

## Can I install and configure both?

Yes. Hosted Cloud and Connected Local are separate **profiles**. Running both init paths keeps both credential sets on disk:

```bash
# Hosted Cloud (default)
am init

# Connected Local (opt-in; needs Docker + OPENAI_API_KEY)
export OPENAI_API_KEY="sk-..."
am init --local
```

Cloud credentials live under a profile named like `hosted-cloud-<project-id>`. Local typically uses the profile name `local`. They coexist — init does not delete the other profile.

## After am init --local, am I on local?

Usually yes for the **default** profile: the last successful init that selected a path becomes the active default. Confirm instead of guessing:

```bash
am config profile list
am config profile show
```

`list` shows every saved profile. `show` prints the active one (and its backend). If you still need Hosted Cloud as the default after a local init, switch with the commands below.

## How do I switch back to cloud (and vice versa)?

To make Connected Local the **default**:

```bash
am config profile use local
```

To switch back, replace the example with the exact Hosted Cloud profile name from `am config profile list`:

```bash
cloud_profile="hosted-cloud-example"
am config profile use "$cloud_profile"
```

Re-run init when you need to reselect a project or refresh credentials:

```bash
am init
am init --local
```

Full walkthroughs: [Quickstart](/quickstart) (Hosted Cloud) and [Open Source Quickstart](/open-source/quickstart) (Connected Local).

## How do I see which profile is active?

```bash
am config profile list
am config profile show
```

Also useful after a local setup: `am instance status` (what Connected Local connected). For MCP host wiring vs the active profile: `am integrate doctor`.

## One-off override vs changing the default

| Goal | Mechanism | Persists? |
| --- | --- | --- |
| Change the default for every later `am` command | `am config profile use <name>` | Yes |
| One command only | `am --profile <name> …` | No |
| One shell / process only | `ATOMICMEMORY_PROFILE=<name> am …` | No (env for that process) |

For a single command, use your saved profile name in place of `hosted-cloud-example`:

```bash
cloud_profile="hosted-cloud-example"
am --profile local memory search "seat preference"
am --profile "$cloud_profile" memory search "seat preference"

# or:
ATOMICMEMORY_PROFILE=local am memory search "seat preference"
ATOMICMEMORY_PROFILE="$cloud_profile" am memory search "seat preference"
```

`--profile` / `ATOMICMEMORY_PROFILE` do **not** change the saved default. Only `am config profile use` (or a later init that selects a path) does.

## MCP and hooks pin the profile at install time

Agent MCP configs and hooks capture the profile that was active when you installed them. Switching the CLI default later does **not** rewrite those host configs automatically.

**Hosted Cloud (0.5.0):** Skip `am integrate`. Before supplying the new key, [clear the old endpoint and credentials](/cli/environment#switch-back-to-cloud) from the host and its launcher. Update the key and user ID in your [manual MCP setup](/integrations/mcp), check any hook settings and restart the host. If you used `am integrate`, [check the saved scope](/cli/reference#repair-cloud-mcp). Verify the change by recalling a test preference in a new chat.

**Connected Local:** If you installed with `am integrate`, rerun it with the Local profile active. For manual setups, update the Core URL and matching token together. Restart the host. For CLI-managed entries, check the profile with:

```bash
am integrate doctor
```

## Related docs

-   [CLI](/cli) — install, `am init`, doctor, defaults
-   [Quickstart](/quickstart) — Hosted Cloud first memory loop
-   [Open Source Quickstart](/open-source/quickstart) — Connected Local
-   [Troubleshooting](/cloud/troubleshooting) — failed init and doctor recovery
-   [Migrate to Atomic Memory](/cloud/how-to/migrate) — export requires an active Local profile
