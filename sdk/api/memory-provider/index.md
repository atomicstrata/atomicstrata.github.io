# MemoryProvider contract

This is the authoring contract for anyone implementing a `MemoryProvider`. It describes **what you owe the SDK** when you plug a backend in, not the full type surface (for that, see the [reference overview](/sdk/api/overview)).

## Core obligations

Every provider must implement these methods. No exceptions.

| Method | Obligation |
| --- | --- |
| `name: string` | Stable identifier used for registry lookup and capability reports. Match the key used in `MemoryClient`'s `providers` config. |
| `ingest(input)` | Accept one of the declared `ingestModes` (`text`, `messages`, `verbatim`). Return `IngestResult` describing what was created / updated / unchanged. |
| `search(request)` | Return a `SearchResultPage`. Honour `limit` and `scope`. Scope-invisible data must not surface. |
| `get(ref)` | Return the memory or `null`, never throw for "not found". |
| `delete(ref)` | Idempotent. Deleting a missing memory is not an error. |
| `list(request)` | Paginate via `cursor`. Respect `scope` and `filter`. |
| `capabilities()` | Return the full `Capabilities` object, honestly (see below). |

Extending `BaseMemoryProvider` is the supported path. It provides scope-validation scaffolding and a default `getExtension` implementation that relies on your declared capabilities.

## The honesty rule for capabilities

`capabilities()` is a declaration, not a hope. Apps read it and branch. Misrepresenting capabilities breaks callers in ways that are hard to debug.

-   If `extensions.package` is `true`, `getExtension('package')` must return a real `Packager`. The default `BaseMemoryProvider.getExtension` returns `this` when the capability is true, so the subclass must implement `package(request)` on itself.
-   `requiredScope` is `{ default: Array<keyof Scope>, ingest?: ..., search?: ..., ... }`. If `'user'` appears in `default` (or any per-operation override), every request for that operation missing `scope.user` should be rejected before any network call. `BaseMemoryProvider.validateScope` does this for you when called.
-   `ingestModes` lists the shapes you accept. Rejecting an unlisted mode is fine; accepting one outside the list is not.

## Extension resolution

The default `getExtension<T>(name)` on `BaseMemoryProvider`:

1.  Looks up `name` in `capabilities().extensions`.
2.  If the flag is `true`, returns `this` (your subclass, which must implement the extension's methods).
3.  Otherwise returns `undefined`. `customExtensions` describes metadata only. Override `getExtension` to return your custom handles and delegate standard keys to `super.getExtension`.

For standard extensions implemented on the subclass itself, declare the capability and inherit the default resolution. Override `getExtension` for custom handles or when a standard extension lives on a different object.

## Extension interfaces (reference list)

| Capability key | Interface | What it adds |
| --- | --- | --- |
| `package` | `Packager` | `package(req)` returning a token-bounded `ContextPackage` |
| `temporal` | `TemporalSearch` | `searchAsOf(req)` for point-in-time queries |
| `versioning` | `Versioner` | `history(ref)` returning version timeline |
| `update` | `Updater` | `update(ref, content)` in-place |
| `graph` | `GraphSearch` | `searchGraph(req)` traversing relationships |
| `forget` | `Forgetter` | `forget(ref, reason)` explicit deletion with metadata |
| `profile` | `Profiler` | `profile(scope)` generating user/scope summaries |
| `reflect` | `Reflector` | `reflect(query, scope)` generating insights |
| `batch` | `BatchOps` | `batchIngest(inputs)` and similar bulk APIs |
| `health` | `Health` | `health()` returning a liveness status |

If you want to offer a capability not on this list, use `customExtensions`, the registry passes arbitrary objects through `getExtension(name)`. Apps that use custom extensions cast the return value to the expected type.

## Lifecycle

-   **`initialize?()`**, optional. Runs once after construction. The right place for health checks, warm-up, long-lived connections.
-   **`close?()`**, optional. Release connections, flush caches. Callers invoke it directly on the provider when they need teardown; `MemoryClient` itself does not drive it.

Both are async. Both may throw; `initialize` errors propagate to the caller of `MemoryClient.initialize()`.

## Error expectations

Memory operations use the `MemoryProviderError` hierarchy:

-   `MemoryTransportError` for connection failures, timeouts, or cancellation, including failures while reading a response body.
-   `UnsupportedOperationError` for an unsupported operation.
-   `InvalidScopeError` for missing required scope fields.
-   `RateLimitError` for provider rate limits.
-   `MemoryProviderError` for other provider failures.

`BaseMemoryProvider` preserves these errors and wraps other operation failures in `MemoryProviderError`. Providers that implement `MemoryProvider` directly must classify failures at their own operation boundary.

`NetworkError` and `ConfigurationError` belong to the separate `AtomicMemoryError` hierarchy. Do not use `NetworkError` for memory-provider transport failures. Reserve `ConfigurationError` for configuration validation before memory operations. Keep backend response bodies, credentials, and error causes out of public logs and model output. See [Errors](/sdk/api/errors) for handling examples.

## Minimal example

See [Writing a custom provider](/sdk/guides/custom-provider) for the end-to-end minimal implementation that satisfies this contract.

## Next

-   [Errors](/sdk/api/errors), the error hierarchy your provider should throw into
-   [Capabilities](/sdk/concepts/capabilities), the runtime contract apps rely on when they consume your provider
