# Hermes Agent

Atomic Memory integrates with Hermes as a native Python memory provider. Unlike the MCP-backed coding-agent plugins, Hermes exposes lifecycle hooks directly to memory providers, so the Atomic Memory integration can participate in prefetch, turn sync, and session shutdown without routing through an MCP stdio process.

The provider is backed by the published `atomicmemory` Python SDK, keeping Hermes-specific code focused on registration, lifecycle hooks, and tool schemas while memory semantics stay in the SDK.

## Start with Hosted Cloud

Hosted Cloud is the default path and requires no Docker or model-provider key. Complete the [Atomic Memory quickstart](/quickstart), then follow [Hermes Cloud](/integrations/coding-agents/hermes/cloud) to install the provider and connect it to your Cloud project.

## Or choose Connected Local

To keep memories in Core on your machine, use [Hermes Local](/integrations/coding-agents/hermes/local). Connected Local keeps the same native provider lifecycle and explicit tools while changing the backend URL and credential.
