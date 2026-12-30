# Python SDK

The [`atomicmemory` package on PyPI](https://pypi.org/project/atomicmemory/) is a client for memory and artifact storage. Python requires explicit provider configuration and offers separate synchronous and asynchronous clients.

## Install

```bash
python -m pip install atomicmemory==1.1.4
```

## Quickstart: Hosted Cloud

Set `ATOMICMEMORY_API_KEY` in your server environment to a dedicated [Cloud project key](/cloud/how-to/api-keys). Python SDK 1.1.4 requires `api_url`, so keep the address in the client and read the secret at runtime.

```python
import os
from atomicmemory import MemoryClient

with MemoryClient(providers={"atomicmemory": {
    "api_url": "https://api.atomicstrata.ai",
    "api_key": os.environ["ATOMICMEMORY_API_KEY"],
}}) as memory:
    memory.initialize()

    memory.ingest(
        {
            "mode": "text",
            "content": "Simulation batch 17 showed two distinct trajectory regimes.",
            "scope": {"user": "demo"},
        }
    )

    page = memory.search(
        {
            "query": "What happened in simulation batch 17?",
            "scope": {"user": "demo"},
        }
    )
    for hit in page.results:
        print(hit.memory.content, hit.score)
```

`MemoryClient` takes the same provider map as the TypeScript client, in snake\_case. For a self-hosted backend, point `api_url` at your Core instance (`http://localhost:17350` after the [Open Source quickstart](/open-source/quickstart)) and set `CORE_API_KEY` from `am instance status --show-secrets` in a private terminal. Pass `os.environ["CORE_API_KEY"]` as `api_key`.

For local embeddings, run `python -m pip install 'atomicmemory[embeddings]==1.1.4'`.

## The full client: memory plus storage

`AtomicMemoryClient` wraps the memory namespace together with artifact storage and takes a single connection config:

```python
import os
from atomicmemory import AtomicMemoryClient

with AtomicMemoryClient({
    "apiUrl": "http://localhost:17350",
    "apiKey": os.environ["CORE_API_KEY"],
    "userId": "demo",
}) as client:
    client.memory.initialize()

    page = client.memory.search({"query": "seat preference", "scope": {"user": "demo"}})

    artifact = client.storage.put({
        "mode": "pointer",
        "uri": "https://example.com/manual.pdf",
        "contentType": "application/pdf",
    })
    print(artifact.artifact_id)
```

## Async

Every client has an async twin with the same surface:

```python
import asyncio
import os
from atomicmemory import AsyncMemoryClient

async def main() -> None:
    async with AsyncMemoryClient(
        providers={"atomicmemory": {"api_url": "http://localhost:17350", "api_key": os.environ["CORE_API_KEY"]}}
    ) as memory:
        await memory.initialize()
        page = await memory.search({"query": "seat preference", "scope": {"user": "demo"}})
        for hit in page.results:
            print(hit.memory.content)

asyncio.run(main())
```

`AsyncAtomicMemoryClient` does the same for the full client.

## AtomicMemory-specific features

With the `atomicmemory` provider configured, a typed handle exposes backend-specific routes in the categories `lifecycle`, `audit`, `lessons`, `config`, and `agents`:

```python
trail = client.memory.atomicmemory.audit.trail(memory_id="mem-123", user_id="demo")
health = client.memory.atomicmemory.config.health()
```

## Differences from the TypeScript SDK

-   Method and field names are snake\_case (`page.results`, `hit.memory.content`, `artifact.artifact_id`); connection config keys in `AtomicMemoryClient` match the TypeScript spelling (`apiUrl`, `apiKey`, `userId`).
-   Results are Pydantic models, not plain dicts.
-   Clients are context managers; use `with` / `async with` (or call `close()`).
-   Sync and async are separate classes rather than one promise-based client.

The [provider model](/sdk/concepts/provider-model) and [scopes and identity](/sdk/concepts/scopes-and-identity) concepts carry over unchanged.
