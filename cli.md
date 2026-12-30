# Atomic Memory CLI

Use `am` to save a fact and find it later, even from another terminal. You need macOS or glibc Linux and an [Atomic Memory account](https://memory.atomicstrata.ai). This example uses Hosted Cloud. To store memories on your machine instead, follow the [Connected Local quickstart](/open-source/quickstart).

## Install

Run this in an interactive Bash or zsh terminal. Sign in and accept Hosted Cloud. Complete onboarding if prompted. If there's only one Cloud project, `am init` selects it automatically. No Docker or model-provider key is required. If you've used another backend or set scope variables, [clear old settings first](/cli/environment#switch-back-to-cloud).

```bash
curl --proto '=https' --tlsv1.2 -fsSL https://get.atomicstrata.ai/install.sh | sh -s -- --init
source "$HOME/.atomicmemory/env"
```

Already installed `am`? Run `am init` if you still need to set up a project. Check `am config profile show` before writing. Use `user_001` only in a private test project. In a shared project, substitute your own unique ID in both commands.

## Save a memory

```bash
am --scope-user user_001 memory ingest "For trip K72 I prefer a window seat."
```

## Find it again

```bash
am --scope-user user_001 memory search "Which seat should I book for trip K72?"
```

Look for a result that mentions **K72** and **window seat**. You can use different words from the original note. If the result is empty, give extraction time to finish and repeat the search before writing again.

## Next steps

-   [Connect your coding agent](/integrations/mcp) to recall this preference in a new chat.
-   [Manage memories](/cli/memory) to inspect a record, correct a fact or delete your test data.
-   [Automate with JSON](/cli/automation) when you need memory in a script.
-   [Environment variables](/cli/environment) for custom endpoints, credentials and scope.
-   [CLI reference](/cli/reference) covers flags, profiles, local instances and migration.

## Setup help

### Init & doctor

If `am` is missing, run `source "$HOME/.atomicmemory/env"`. Check `am --version` and `am init --help`. These examples use 0.5.0. If `--cloud` or `--local` is missing, [update the installation](/cli/reference#install). Run `am doctor` for connection checks. See [Troubleshooting](/cloud/troubleshooting) for sign-in, key limits and Local smoke tests.

### Agent host MCP: manual install

On Hosted Cloud with `am` 0.5.0, skip the `am integrate` suggestion after init. It can select the wrong user and hide saved memories from search. Follow your [agent's MCP guide](/integrations/mcp) with a separate key, or [repair an existing entry](/cli/reference#repair-cloud-mcp).

#### Load a host key in Bash or zsh

Use a dedicated shell. For Cloud, [clear old overrides](/cli/environment#switch-back-to-cloud). For Local, [set the Core URL first](/cli/environment#change-the-endpoint). Paste the matching Cloud project key or Local Core token at the hidden prompt.

```bash
unset ATOMICMEMORY_API_KEY
printf 'Memory key: '; IFS= read -rs ATOMICMEMORY_API_KEY && test "${#ATOMICMEMORY_API_KEY}" -gt 0 && export ATOMICMEMORY_API_KEY && printf '\n'
```

Launch the agent from this shell only after entering the key. Run `unset ATOMICMEMORY_API_KEY` when finished and before switching backends.

### Other installation options

For Docker or Apple Silicon setup, see [Connected Local](/open-source/quickstart). For the separate `atomicmemory` npm command, see [legacy CLI](/cli/reference#core-cli-atomicmemorycli).
