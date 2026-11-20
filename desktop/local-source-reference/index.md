# Local source reference

This reference applies to the local Google Drive, Granola, Slack, and Linear source engine. Cloud ingestion and automatic cloud upload are outside this release.

## Provider authorization

| Provider | Authorization and access |
| --- | --- |
| Google Drive | Native OAuth with PKCE and read-only access. Recursive folder collection requires permissions that cover descendants. Public distribution requires the applicable Google verification. |
| Granola | A user-created Business or Enterprise API key. Granola has no documented identity endpoint; the connection is bound to the saved key and selected accessible resources. |
| Slack | Native OAuth with PKCE and read-only user scopes. Current user identity and channel membership are checked when reading. |
| Linear | Native OAuth with PKCE and read permission. Organization and selected team or project membership are checked on reads. |

Slack uses a public PKCE client without a client secret. Google's registered installed-client flow also requires its desktop installation credential; that is not a user token or a confidential server secret. Provider access and refresh tokens and encryption keys stay in Keychain. Credentials travel to the source engine through a private input pipe, never through command-line arguments or the persisted job journal.

## Formats and bounds

| Content | Behavior or limit |
| --- | --- |
| Google Docs | Official plain-text export. |
| Google Sheets | Official XLSX export, converted locally with sheet names and cell boundaries. No spreadsheet recalculation or layout fidelity guarantee. |
| Google Slides | Official PPTX export, converted locally in slide order. |
| PDFs | Local text extraction. Image-only, protected, or malformed PDFs can require attention. OCR is not included in this release. |
| Markdown and text | UTF-8 text normalized locally. |
| Binary document input | At most 8 MiB per document. |
| Normalized source text | At most 256 KiB per item. |
| Drive traversal | At most 500 folders per selected traversal. Exceeding the bound fails explicitly; it does not certify partial coverage. |
| Selected resources | At most 500 selected IDs per connection. |
| Slack history | Initial 30-day window, bounded pages, threads, and a paced audit of previously imported items. |
| Granola transcripts | Separate opt-in, paginated reads, and the same normalized-text bound. |

Drive traversal handles moves and current folder ancestry. A shortcut cannot expand a selected folder into an unselected part of the account. Accessible shared-drive roots can be selected. Unsupported non-document formats do not become memories.

Binary conversion runs in an isolated child process with bounded input, output, and execution time. No remote document converter or inference service is used.

## Scheduling and completed coverage

Connections become due immediately after import confirmation. Subsequent checks run hourly. **Sync now** requests an earlier check of the same scheduled work; the manual request itself is not retained after quitting the app.

All four providers use scheduled retrieval. A provider edit does not trigger an immediate import. **Sync now** requests an earlier check through the same queue and does not bypass provider retry deadlines.

Cursors advance after Core acknowledges the associated source records. Restarting after a lost response reuses the pending operation rather than creating a new memory. Sleep and offline periods delay work; catch-up resumes when the app and provider are available.

An HTTP success, a preview, or an incomplete page is not completed coverage. A timeout, rate limit, or server error is not evidence of deletion. Historical Slack changes are detected through paced point reads; provider limits can delay that audit.

## Local identity and access

A persistent local profile and store identify the source collection. They do not require a cloud project or replica enrollment. Local extraction and embedding models must be ready before importing. There is no remote inference fallback.

Verified provider access grants a bounded 24-hour offline source lease. Known authorization rejection or withdrawal suspends affected support sooner. An offline Mac cannot discover a remote permission change immediately. Pause preserves the current verified lease until its original deadline. Disconnect hides source memories immediately and removes the credential while retaining local data. Neither action renews a lease.

Atomic logout locks the collection, removes access from the selected agent file, and stops the source engine and local runtime. Signing in again does not upload local data or change the selected provider account silently.

## Storage and removal

The source engine persists selections, due times, cursors, operation IDs, and pending content in an encrypted profile journal. Core encrypts pending source content with a separate key. Extracted memories and source evidence use Core's standard local PostgreSQL tables.

A missing encryption key preserves ciphertext and disables access. The app does not generate a replacement key over an existing journal or source store.

Source deletion, confirmed loss of access, selection narrowing, and **Remove source data** retract the affected source support. Other independently supported or user-authored facts remain. Confirmed **Remove source data** also clears the corresponding encrypted pending content and removes the saved provider credential.
