# Atomic Memory CLI

Use `am` to save a fact and find it later, even from another terminal. You need macOS or Linux and an [Atomic Memory account](https://memory.atomicstrata.ai). This example uses Hosted Cloud. To store memories on your machine instead, follow the [Connected Local quickstart](/open-source/quickstart).

## Install

Run this in Bash or zsh. Sign in when the browser opens and select a private test project. No Docker or model-provider key is required. If you previously used Local, [clear old settings first](/cli/environment#switch-back-to-cloud).

```bash
curl --proto '=https' --tlsv1.2 -fsSL https://get.atomicstrata.ai/install.sh | sh -s -- --init
source "$HOME/.atomicmemory/env"
```

Already installed `am`? Run `am init` to choose a project. If you already selected one, skip straight to the next step.

## Save a memory

```bash
am --scope-user user_001 memory ingest "For trip K72 I prefer a window seat."
```

`user_001` tells Atomic Memory whose preference this is. In a shared project, replace it with a unique ID for the person and reuse that ID on every read.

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

`am init` saves a key for the CLI. To connect a coding agent, choose its [MCP guide](/integrations/mcp) and use a separate credential.

#### Load a host key in Bash or zsh

For Local only, set the Core URL in the agent configuration first. At the hidden prompt, paste the matching Cloud project key or Local Core token:

```bash
printf 'Memory key: '; IFS= read -rs ATOMICMEMORY_API_KEY && export ATOMICMEMORY_API_KEY
```

Launch the agent from this shell. Run `unset ATOMICMEMORY_API_KEY` when finished and before switching backends.

#### Known product defects (am integrate)

On Hosted Cloud, `am integrate` in 0.5.0 can hide new memories behind a namespace filter and reuse the same OS username for different people. Use [manual setup](/cli/reference#known-product-defects-am-integrate) with an explicit user ID and no namespace.

For Docker or Apple Silicon setup, see [Connected Local](/open-source/quickstart). For the separate `atomicmemory` npm command, see [legacy CLI](/cli/reference#core-cli-atomicmemorycli).
