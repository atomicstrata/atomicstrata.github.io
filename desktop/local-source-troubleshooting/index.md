# Local source troubleshooting

## A provider is unavailable

Use a build with that provider's native authorization registration enabled. Google Drive, Slack, and Linear require registered public PKCE clients. Granola requires Business or Enterprise API access.

A browser sign-in to Atomic is separate from provider authorization. Do not paste an Atomic API key into a provider connection.

## A connection requests reconnection

Reconnect the original provider account and confirm the selected resources. A rejected credential, withdrawn permission, or uncertain rotating-token refresh can suspend the affected source. The app does not substitute another account or retry an old refresh token after an uncertain rotation.

For Granola, confirm that the original API key still has access to the selected notes or folders. When reconnecting an existing connection, use the original key.

## An import is incomplete

On the connection card, choose **Inspect → Sync history** and inspect the reported error. A rate limit waits for the provider's retry time. A missing local model must be installed or started before collection continues.

Check [format and size limits](/desktop/local-source-reference#formats-and-bounds) for a failed document. A large traversal or malformed document can fail a page without advancing its cursor. A preview count does not prove a completed import.

Do not delete the encrypted journal to retry an import. Pending operation identities allow safe restart and prevent duplicate commits.

## Nothing updates while the window is closed

Open **Settings → Sources**, enable **Keep running in the background**, and check its macOS registration status. Closing the window continues work only while the registered app process remains available. Explicit **Quit**, a stopped user session, or a sleeping Mac stops collection.

Open the app again and choose **Sync now**. Launch, wake, and network recovery request catch-up; the app does not wake the Mac to meet a deadline.

## Source memories are locked offline

Source access lasts up to 24 hours after verified provider access. Restore network access. For an active connection, choose **Sync now**; for a paused connection, choose **Manage → Resume updates**, then **Sync now**. If the app requests reconnection, choose **Manage → Reconnect…** with the original provider account and allow an authorized read. Pausing does not extend that deadline.

Known revocation can lock affected support immediately. Going offline cannot extend a lease or conceal a previously detected rejection.

## A selected agent cannot read memories

Check the source collection's access state. In **Settings → Sources**, choosing **Use source memories** checks compatible packages; resolve any reported package error. The prepared local-source client versions are CLI 0.5.0, MCP 0.3.0, and SDK 1.3.0. Package publication is required before activation.

A locked selected collection fails closed. Restarting an agent does not permit fallback to personal or cloud memories. To select personal memories instead, sign in to Atomic if signed out, wait for Sources to be ready, then choose **Use personal memories** in **Settings → Sources**. These controls are unavailable while the app account is locked or Sources is not ready.

## Removal is still pending

Retry **Manage → Remove source data…** on the connection card and confirm **Remove source data**. Removal finishes after Core durably acknowledges source withdrawal. A closed window or a queued action does not prove erasure.

A remaining fact can have independent support from another authorized source or from a personal memory. Inspect its evidence before concluding that removal failed.

## An encryption key is unavailable

Unlock Keychain and retry under the original local profile. If the key cannot be recovered, keep the existing encrypted data and use the app's recovery guidance. Do not replace its key or delete the journal to hide the failure.

Diagnostic reports should contain item IDs, safe error codes, and run status. Keep provider credentials and raw source text out of support messages.

## A provider edit has not appeared yet

Sources retrieve changes on hourly checks while the app runs; provider events do not trigger immediate updates. Choose **Sync now** to request an earlier check, then wait for a completed run.

Check the selected resources, provider access, local runtime, and sync history if the edit is still missing. Sleep, offline periods, and provider retry deadlines can delay completion. A queued or partial run is not proof that the edit has been imported.
