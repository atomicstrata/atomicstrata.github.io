# Hermes Cloud

Give Hermes Agent persistent memory backed by Hosted Cloud. Cloud is the default Atomic Memory setup and does not require Docker or a model-provider key.

Use a separate gateway process and profile for each person, with a dedicated Cloud project and key. A shared fallback user can mix different people's turns. `siloed` limits recall by source integration, not by person.

You need Node.js 22 or newer for the provider installer.

Choose what Hermes sends to Cloud

The default `hybrid` mode sends queries for background recall and syncs both the user's message and the assistant's response to Cloud after a turn. `context` does the same but hides the tools. Start in `tools` mode for explicit tool calls only, with no background recall or turn sync.

## 1. Initialize Hosted Cloud

Select a test project for the gateway checks and use a dedicated test identity. If the Quickstart already selected that project and `am` is available in this shell, continue to step 2.

```bash
unset ATOMICMEMORY_API_KEY
export ATOMICMEMORY_API_URL=https://api.atomicstrata.ai
curl --proto '=https' --tlsv1.2 -fsSL https://get.atomicstrata.ai/install.sh | sh -s -- --init
source "$HOME/.atomicmemory/env"
```

Plain `am init` signs you in, selects a Cloud project, and stores the CLI's project credential. See the [Quickstart](/quickstart) if you want to verify an ingest and search before connecting Hermes.

## 2. Install the provider and create a credential

The npm installer copies provider files. In the Python 3.10+ environment that runs Hermes, install the provider's SDK dependency if it's missing:

```bash
unset ATOMICMEMORY_API_KEY
export ATOMICMEMORY_API_URL=https://api.atomicstrata.ai
python -m pip install "atomicmemory>=1.1.2,<2"
npx -y @atomicmemory/hermes-plugin@0.2.3 install
am key create hermes
export ATOMICMEMORY_PROVIDER=atomicmemory
export ATOMICMEMORY_SCOPE_USER="hermes-test-a"
export ATOMICMEMORY_MEMORY_MODE=tools
```

Use your secret manager or the [hidden prompt](/cli#load-a-host-key-in-bash-or-zsh) to set `ATOMICMEMORY_API_KEY` to the one-time secret printed by `am key create`.

## 3. Select the provider

```bash
hermes memory setup
hermes memory status
```

Select `atomicmemory`, enter the test identity for `scope_user` and choose `shared` (the setup default) for `memory_scope`. Check that `hermes memory status` shows the provider as available. This checks the CLI profile, not the identity of a gateway session.

For a gateway, set all five variables from step 2 in the service environment or the active profile's `.env` **if the service loads it**. Protect that file. Shell exports do not update a running service. Keep the key out of JSON.

## 4. Check the effective user and mode before starting a session

The [0.2.3 provider](https://github.com/atomicstrata/atomicmemory/tree/a5e1060c38b7dc786983988d4d66fa818a98e2de/plugins/hermes) uses the first available identity in this order:

1.  A nonblank `user_id` supplied by Hermes when it initializes the provider.
2.  `scope_user` saved in `$HERMES_HOME/atomicmemory.json` (default `~/.hermes/atomicmemory.json`).
3.  `ATOMICMEMORY_SCOPE_USER`, then `USER`, `USERNAME`, or `hermes-user`.

In the active profile's JSON, update `scope_user` or remove just that key to use the environment fallback. Set `"memory_mode": "tools"` there too: saved `memory_mode` overrides `ATOMICMEMORY_MEMORY_MODE`. The separate `memory_scope` setting overrides `ATOMICMEMORY_MEMORY_SCOPE`. Use `"memory_scope": "siloed"` for Hermes-only recall or `"memory_scope": "shared"` for cross-integration recall. Preserve other settings. Neither scope separates users.

Restart Hermes, including the gateway, and open a fresh session. A channel can supply a different ID from the CLI. If the host supplies the wrong ID, fix the host mapping. Editing `.env` or JSON cannot override it.

## 5. Verify from the gateway channel

1.  In the actual gateway session, check the `Active. User: …` line in the AtomicMemory context for **both** the expected test ID and `Memory mode: tools`. If the channel hides this context, inspect just that line from the running provider's `system_prompt_block()` in a trusted gateway debugger. A search request's `user_id` cannot distinguish `tools` from `hybrid`. If you can't verify both values, keep using synthetic data only.
2.  Replace `H83` with a fresh code for this run. Call `atomicmemory_conclude` with `conclusion: "For test trip H83 I prefer an aisle seat."` and `content_class: "summary"`. In a fresh session with the same identity, call `atomicmemory_search` with `query: "Which seat for test trip H83?"`. Check the preference in the result and [in Cloud](/integrations/overview#verify-the-cloud-user) under the gateway's effective user ID.
3.  In the same test project, repeat the search with a second synthetic identity in an isolated test profile. Verify that profile's ID and mode as in step 1. The new record must be absent. A new chat alone does not change the user. If both accounts resolve to one ID, stop and separate their gateway profiles or correct the host mapping before using real data.

Keep `tools` for explicit writes. Only enable `hybrid` after checking the intended user's identity and approving automatic uploads. Restart after changes.

## Connected Local option

To run Core on your machine instead, follow [Hermes Local](/integrations/coding-agents/hermes/local). The provider lifecycle and tools stay the same; only the backend URL and credential change.
