# Import memories from local sources

Connect a source, choose the content to include, preview the import, and create memories on your Mac. Documents, messages, and meeting notes can produce zero or several memories. Open a resulting memory to inspect its original source.

Release availability

This guide accompanies the local-sources release under verification. Provider authorization, signed Mac packaging, and live import checks must pass before distribution. A provider can remain unavailable in a build whose native authorization registration is not configured.

## Connect a source

1.  Choose **Sources** in the sidebar.
2.  For your first connection, choose **Connect** on the provider card. To add another connection, choose **Add source**, then Google Drive, Granola, Slack, or Linear. If a provider shows **Setup details**, its authorization registration is not configured in this build.
3.  Complete authorization with the provider. For Granola, enter a user-created API key with the required access.
4.  Confirm the displayed provider account.
5.  Choose the files, folders, channels, teams, projects, or notes to include.
6.  Choose **Preview** and review the selected content and local destination.
7.  Enable **Allow importing the selected content**. Import remains disabled until you give this consent; changing the selection requires another preview and consent.
8.  Choose **Import**.
9.  Inspect imported items and the resulting memory IDs when the run completes.

Nothing is selected account-wide by default. Selecting a folder includes supported descendants and supported future files. A preview is bounded and can show fewer items than the eventual import.

Provider reads, conversion, extraction, embeddings, pending content, and memory storage stay on the Mac. Signing in to Atomic does not authorize a provider or upload its content. This flow does not create a cloud collection.

## Choose the content

| Source | Selection |
| --- | --- |
| Google Drive | Selected files and folders, including accessible shared-drive folders. Supported formats are Google Docs, Sheets, Slides, PDFs with extractable text, Markdown, and plain text. |
| Granola | Selected folders or notes and their summaries. Enable **Include transcripts** separately to include meeting transcripts. Business or Enterprise API access is required. |
| Slack | Selected channels accessible to the connected user, including private or shared channels. The initial history window is 30 days. Threads are included; direct messages and file downloads are excluded. |
| Linear | Selected teams or projects, with issue descriptions, status, and comments. Archived issue history can remain available; trashed issues withdraw their source support. |

See [Supported formats and limits](/desktop/local-source-reference) before importing large folders or extensive channel history.

## Inspect the result

1.  In **Sources**, choose **Inspect** on the connection card.
2.  Inspect the **Imported items** and **Sync history** tabs.
3.  Open an item's original source link or resulting memories.
4.  Open **Memory** to browse and search personal and source-backed memories together. Provider labels and original-source links distinguish source memories.

Personal and source memories share a browsing surface but retain separate storage and access ownership. The source collection is read-only through connected agents. Source edits come from the provider and update only the support supplied by that source.

Facts from different source items can remain as separate memories. Matching whole facts can share independent support. A source that repeats only part of a fact does not keep details supplied only by another source after that other source loses access.

A changed opinion or preference creates a memory for the new value before the app withdraws that item's old support. Another source can keep the older fact visible.

## Update memories

1.  Open **Sources** and check **Last synced**, then choose **Inspect → Sync history** for run details.
2.  Choose **Sync now** to request an update.
3.  Wait for a completed run before relying on its coverage time.

Automatic checks run hourly while the app is available. A provider rate limit, sleep, or missing local model can delay completion. Partial, waiting, and throttled runs do not count as completed coverage. While the local runtime finishes an item, retries preserve its pending revision. Repeated updates reuse durable source identities rather than creating a second copy of the same revision.

Google Drive uses the same scheduled retrieval as the other sources. Provider edits do not trigger an immediate import. Choose **Sync now** to request a check before the next hourly run, subject to provider retry limits.

## Keep collection running

1.  Open **Settings → Sources** and enable **Keep running in the background**.
2.  Approve the registration in macOS Login Items if macOS requests it.
3.  Check the registration status in the app.

When enabled, closing the window leaves the app collecting in the current user session. **Quit** stops collection until the app opens again or the user next logs in. When background operation is disabled, keep the app running to collect updates.

The app does not wake a sleeping Mac. Launch, wake, and network recovery request incremental catch-up. Missed hourly checks coalesce into one catch-up instead of replaying each missed tick.

## Pause, disconnect, or remove

1.  On the connection card, choose **Manage → Pause updates** to stop updates and retain stored data. Pausing does not renew provider access: memories remain readable only until their current access lease expires, at most 24 hours after verification.
2.  Choose **Manage → Disconnect and hide memories** to stop collection and remove the saved provider credential. This action takes effect without a confirmation dialog. Source memories hide immediately; stored source data remains until removed. Reconnect and verify provider access before using it again.
3.  Choose **Manage → Remove source data…**, then confirm **Remove source data** to withdraw the source's evidence, clear its pending content, and remove the saved provider credential.
4.  Wait for removal to confirm completion. If it remains pending, retry **Manage → Remove source data…**.

A fact supported independently by another authorized source or by your own writing can remain after removal. A pending removal does not prove that source support has been removed.

Narrowing a selection withdraws resources outside the new selection. The app does not silently retain content that the connection is no longer authorized to read.

## Use source memories with agents

1.  Open **Settings → Sources** and choose **Use source memories**.
2.  The app checks compatible packages when you choose this action. Resolve any reported package error before continuing.
3.  Restart the supported agent host after its configuration changes.
4.  Verify that the agent retrieves a source memory and its original-source link.

The prepared release requires CLI 0.5.0, MCP 0.3.0, and SDK 1.3.0. Unpublished packages do not satisfy activation. The selected agent capability permits source reads; it does not permit ingestion, correction, deletion, or source configuration.

A connected agent can receive retrieved memory text and handle it under its own model and privacy settings. Read-only access limits changes to the source collection; it does not promise local-only downstream processing by the agent.

When the collection locks, selected agents wait for it to become available. They cannot silently switch to personal or cloud memory. To change that selection explicitly, sign in to Atomic if signed out, wait for Sources to be ready, then choose **Use personal memories** in **Settings → Sources**. These controls are unavailable while the app account is locked or Sources is not ready.

For access expiry, token errors, incomplete imports, or removal failures, see [Local source troubleshooting](/desktop/local-source-troubleshooting).
