# Browser primitives

note

This guide bypasses `MemoryClient`. You get storage, local embeddings, and semantic search, but no provider, no extensions, no remote sync. If you want a backend-agnostic client, start at [Using the atomicmemory backend](/sdk/guides/atomicmemory-backend) instead.

Use `/kv-cache` for local storage, `/embedding` for vectors and `/search` for ranking. The separate `/storage` entry is for server-backed artifacts.

This is the right path when:

-   The data is local to the browser and should not leave
-   You want to prototype without standing up a server
-   You already have application state and just want similarity search over it
-   You're embedding a small, bounded corpus (bundled docs, site content)

## The pipeline

```typescript
import {
  StorageManager,
  IndexedDBStorageAdapter,
} from '@atomicmemory/sdk/kv-cache';
import { EmbeddingGenerator } from '@atomicmemory/sdk/embedding';
import { SemanticSearch } from '@atomicmemory/sdk/search';

// 1. Storage
const adapter = new IndexedDBStorageAdapter();
await adapter.initialize({ dbName: 'my-app' });
const storage = new StorageManager([adapter]);
await storage.initialize();

// 2. Embeddings
const generator = new EmbeddingGenerator({
  model: 'Xenova/all-MiniLM-L6-v2',
  dimensions: 384,
  provider: 'transformers',
});

// 3. Index some documents
const docs = [
  { id: '1', text: 'Prefer gRPC for internal service calls.' },
  { id: '2', text: 'Dark mode uses prefers-color-scheme.' },
  { id: '3', text: 'Postgres pgvector supports cosine distance.' },
];

const search = new SemanticSearch(generator, storage);
for (const { id, text } of docs) {
  const { embedding } = await generator.generateEmbedding(text);
  await search.addContext({ id, content: text, embedding });
}

// 4. Search
const results = await search.search('service communication');
for (const hit of results.slice(0, 3)) {
  console.log(hit.score.toFixed(3), hit.content);
}
await generator.dispose();
await storage.close();
```

`addContext` writes under the `context:` prefix that `search` reads. Reuse the same database name to search those records on a later visit.

## When to graduate to MemoryClient

The moment you need any of these, switch to the top-level client:

-   Remote sync to `atomicmemory-core` or Mem0
-   Multi-device memory
-   Server-side embedding for larger corpora
-   The AUDN mutation model (add / update / delete / no-op) for contradiction-safe writes
-   Context packaging, temporal search, versioning

At that point, the backend owns storage and embedding; the subpath primitives drop out of your data path.

## Trade-offs

| You get | You don't get |
| --- | --- |
| Zero-backend prototyping | Remote sync |
| Data stays on the device | Cross-session persistence unless you use IndexedDB |
| Full control of the indexing strategy | AUDN, versioning, observability |

Both modes are legitimate. Pick the one that matches the constraint.

## Next

-   [Embeddings](/sdk/concepts/embeddings), the default model and caching behaviour
-   [Storage adapters](/sdk/concepts/storage-adapters), the adapter interface if `IndexedDBStorageAdapter` doesn't fit
