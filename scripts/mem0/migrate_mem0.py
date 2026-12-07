#!/usr/bin/env python3
"""Copy memories from Mem0 Platform into Atomic Memory.

Reads every memory for the selected Mem0 users (all pages), then writes each
one to Atomic Memory with the Python SDK, using the Mem0 user_id as
scope.user. With --all-users it reads every memory the Mem0 key can see and
groups them by user_id. Memories with no user_id are counted and skipped
unless --assign-user-id names a user scope for them.

Safe to re-run: a local checkpoint file records the outcome of every write
and is bound to one migration (Mem0 account, Atomic Memory project, mode and
--assign-user-id). Memories that landed are skipped next time. A write whose
outcome is not known (HTTP 202, a timeout or a server error after the request
was sent) is never sent again automatically; see --resolve.

Install (the versions this script is tested with):
    pip install mem0ai==2.2.1 atomicmemory==1.1.4

Environment:
    MEM0_API_KEY           Mem0 Platform API key (not needed for --resolve)
    ATOMICMEMORY_API_KEY   Atomic Memory API key (not needed for --dry-run
                           or --export-only)
    ATOMICMEMORY_API_URL   Optional default for --api-url

The mem0ai package writes a small config under ~/.mem0 (set MEM0_DIR to use
another directory) and sends telemetry unless MEM0_TELEMETRY=false.

Examples:
    python migrate_mem0.py --user-id alice --dry-run
    python migrate_mem0.py --user-id alice --user-id bob
    python migrate_mem0.py --all-users
    python migrate_mem0.py --all-users --assign-user-id mem0-shared
    python migrate_mem0.py --all-users --export-only mem0-export.jsonl
    python migrate_mem0.py --resolve

Docs: https://docs.atomicstrata.ai/cloud/how-to/migrate-from-mem0
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
import random
import shutil
import sys
import time
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, TextIO
from urllib.parse import urlsplit, urlunsplit

DEFAULT_API_URL = "https://api.atomicstrata.ai"
DEFAULT_MEM0_HOST = "https://api.mem0.ai"
DEFAULT_CHECKPOINT = "mem0-migration-checkpoint.jsonl"
DEFAULT_PAGE_SIZE = 100
# --all-users reads every memory that has at least one entity id. Mem0
# requires a non empty filter, and "*" matches any non-null value.
ALL_MEMORIES_FILTER: dict[str, Any] = {"OR": [{"user_id": "*"}, {"agent_id": "*"}, {"app_id": "*"}, {"run_id": "*"}]}
NO_USER_LABEL = "(no user_id)"
MAX_MEM0_PAGE_SIZE = 200
# Atomic Memory accepts at most 32 KB of serialized metadata per memory.
MAX_METADATA_BYTES = 32 * 1024
CONTENT_CLASS = "summary"
PROVENANCE_SOURCE = "mem0"

# The package versions this script is tested with. Other versions get a warning.
TESTED_VERSIONS = {"mem0ai": "2.2.1", "atomicmemory": "1.1.4"}

CHECKPOINT_FORMAT = 2
# Write states recorded in the checkpoint. Before every request the script
# records "sending" and fsyncs it; a later line settles it. A "sending" line
# with no settling line means the process ended while the request may have
# been in flight. sending, pending and unknown are unresolved: the write may
# or may not have been stored, so it is never sent again automatically.
# failed settles a write that was definitely not accepted.
SENDING = "sending"
MIGRATED = "migrated"
PENDING = "pending"
UNKNOWN = "unknown"
FAILED = "failed"
UNRESOLVED_STATUSES = (SENDING, PENDING, UNKNOWN)

WHOAMI_PATH = "/v1/whoami"
RESOLVE_PAGE_SIZE = 100
PARTIAL_SUFFIX = ".partial"
PRIVATE_FILE_MODE = 0o600

EXIT_OK = 0
EXIT_FAILED = 1
EXIT_SETUP = 2
EXIT_UNRESOLVED = 3
EXIT_INTERRUPTED = 130

# Read retries: HTTP statuses worth retrying on a read (timeouts, rate limits
# and server errors). Writes have their own policy, see classify_write_error.
TRANSIENT_STATUSES = {408, 425, 429, 500, 502, 503, 504}
# Error class names that signal a transient read failure in mem0ai,
# atomicmemory or httpx, matched by name so the script works across versions.
TRANSIENT_ERROR_NAMES = {
    "RateLimitError",
    "NetworkError",
    "TimeoutException",
    "ConnectError",
    "ReadTimeout",
    "WriteTimeout",
    "ConnectTimeout",
    "PoolTimeout",
    "RemoteProtocolError",
    "ReadError",
    "WriteError",
}
# httpx errors raised before a connection to the server existed: a write that
# failed this way was never sent, so it is safe to send again.
NOT_CONNECTED_ERROR_NAMES = {"ConnectError", "ConnectTimeout", "PoolTimeout"}
# atomicmemory SDK errors raised while checking the input, before any request.
NOT_SENT_SDK_ERROR_NAMES = {
    "ValidationError",
    "InvalidScopeError",
    "ConfigError",
    "NotInitializedError",
    "UnsupportedOperationError",
}

HELP_DESCRIPTION = """\
Copy memories from Mem0 Platform into Atomic Memory.

Each Mem0 memory becomes one Atomic Memory memory under scope.user equal to
the Mem0 user_id. Mem0 ids, timestamps, categories, metadata and
agent_id / app_id / run_id are kept in the Atomic Memory metadata (verbatim
mode only). The outcome of every write is recorded in a checkpoint file, and
memories that landed are skipped on the next run.

--all-users reads every memory the Mem0 key can see and groups it by user_id.
Memories with no user_id are counted, reported and skipped, unless
--assign-user-id gives a user scope to migrate them under.

The checkpoint belongs to one migration: the Mem0 account, the Atomic Memory
project, the mode and --assign-user-id. A run with different settings is
refused before anything is read or written. Only one writing run can use a
checkpoint at a time. A writing run removes an incomplete last record left by
an interrupted run, and any other damaged line is refused.
"""

HELP_EPILOG = """\
modes:
  default (verbatim)  Each Mem0 memory is stored as exactly one Atomic Memory
                      memory, with content class "summary" and no LLM
                      extraction. Counts match one to one, nothing is
                      re-summarized, and Mem0 fields are kept in metadata.
                      The text is sent with leading and trailing whitespace
                      trimmed and is otherwise unchanged.
  --reconcile         Each Mem0 memory is sent as text, so Atomic Memory's
                      extraction and reconciliation decide what to store.
                      Duplicates and contradictions across memories are
                      merged or superseded, but one Mem0 memory can become
                      zero, one or several memories, the run is slower, and
                      Mem0 metadata is NOT carried over (the API accepts
                      caller metadata only on verbatim writes).

unresolved writes:
  Every write is recorded in the checkpoint before it is sent. A write
  answered with HTTP 202 (pending), one that failed after the request was
  sent (a timeout, a dropped connection or a server error), or one in flight
  when the process ended, may or may not have been stored. The script keeps
  it as unresolved, never sends it again on its own, and stops the run on the
  first unknown outcome. --resolve marks a write as migrated only when a
  memory in Atomic Memory carries its Mem0 id; a memory with identical text
  and no Mem0 id is reported as a candidate, which you can accept with
  --confirm. --retry-unresolved sends again the writes with no match and no
  candidate (add --retry-with-candidates for the rest), which can create a
  duplicate if the earlier write lands later.

exit codes:
  0    every memory was read and written (or skipped, including memories with
       no user_id that --assign-user-id did not cover)
  1    at least one read or write failed, the number of memories read differs
       from the count Mem0 reported, or an export is incomplete; re-run to retry
  2    invalid arguments, missing configuration, a destination that could not
       be verified, or a checkpoint that belongs to a different migration, is
       damaged, or is in use by another run
  3    no failures, but the checkpoint holds unresolved writes; see --resolve
  130  interrupted

Docs: https://docs.atomicstrata.ai/cloud/how-to/migrate-from-mem0
"""


# ---------------------------------------------------------------------------
# Arguments
# ---------------------------------------------------------------------------


def positive_int(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be 1 or more")
    return number


def page_size_arg(value: str) -> int:
    number = positive_int(value)
    if number > MAX_MEM0_PAGE_SIZE:
        raise argparse.ArgumentTypeError(f"Mem0 allows at most {MAX_MEM0_PAGE_SIZE} per page")
    return number


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="migrate_mem0.py",
        description=HELP_DESCRIPTION,
        epilog=HELP_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    who = parser.add_mutually_exclusive_group()
    who.add_argument(
        "--user-id",
        action="append",
        dest="user_ids",
        metavar="ID",
        help="Mem0 user_id to migrate. Repeat the flag for several users.",
    )
    who.add_argument(
        "--all-users",
        action="store_true",
        help=(
            "Read every memory the Mem0 key can see (all pages) and migrate it under its Mem0 user_id. "
            "Memories with no user_id are counted and skipped unless --assign-user-id is set."
        ),
    )
    parser.add_argument(
        "--assign-user-id",
        metavar="ID",
        help=(
            "With --all-users, migrate Mem0 memories that have no user_id under this Atomic Memory "
            "user scope. Their Mem0 agent_id, app_id and run_id are kept in metadata. "
            "Without this flag they are counted and skipped. Recorded in the checkpoint: "
            "once set, later --all-users runs must pass the same value."
        ),
    )
    action = parser.add_mutually_exclusive_group()
    action.add_argument(
        "--dry-run",
        action="store_true",
        help=(
            "Read from Mem0 and report counts per user. Writes nothing and never creates or changes "
            "the checkpoint, but checks that an existing checkpoint belongs to this migration."
        ),
    )
    action.add_argument(
        "--export-only",
        metavar="FILE",
        help=(
            "Write the Mem0 memories to a new JSONL file (owner only permissions) and stop. "
            "Nothing is sent to Atomic Memory. The file is written as FILE.partial and renamed to FILE "
            "only after a complete read. An existing FILE or FILE.partial is never overwritten."
        ),
    )
    action.add_argument(
        "--resolve",
        action="store_true",
        help=(
            "Look up the unresolved writes in the checkpoint (pending or unknown outcome) in Atomic Memory "
            "and mark the ones whose Mem0 id is found in metadata as migrated. Memories with identical text "
            "but no Mem0 id are only reported as candidates (see --confirm). Reads nothing from Mem0 and "
            "writes no memories. Needs only ATOMICMEMORY_API_KEY. Cannot confirm writes made with "
            "--reconcile by lookup."
        ),
    )
    parser.add_argument(
        "--confirm",
        action="append",
        type=parse_confirm,
        default=[],
        metavar="MEM0_ID=ATOMIC_MEMORY_ID",
        help=(
            "With --resolve, mark the unresolved write of MEM0_ID as migrated to the existing Atomic Memory "
            "memory ATOMIC_MEMORY_ID, for example a candidate --resolve reported. Checked first: the id must be "
            "in that user scope, not assigned to another Mem0 memory, and (verbatim mode) hold the same text. "
            "Repeat for several writes."
        ),
    )
    parser.add_argument(
        "--retry-unresolved",
        action="store_true",
        help=(
            "On a migration run, first do the --resolve lookup, then send again the unresolved writes "
            "that are still not found and have no candidate with identical text. A duplicate is possible "
            "if an earlier write lands later."
        ),
    )
    parser.add_argument(
        "--retry-with-candidates",
        action="store_true",
        help=(
            "With --retry-unresolved, also send again the writes for which --resolve reported memories with "
            "identical text, when you are sure those memories are different ones."
        ),
    )
    parser.add_argument(
        "--reconcile",
        action="store_true",
        help="Ingest as text so extraction and reconciliation run. See modes below.",
    )
    parser.add_argument(
        "--include-expired",
        action="store_true",
        help=(
            "Also copy Mem0 memories past their expiration_date (Mem0 leaves them out by default). "
            "The date is kept in metadata only; Atomic Memory does not expire them."
        ),
    )
    parser.add_argument(
        "--api-url",
        default=os.environ.get("ATOMICMEMORY_API_URL") or DEFAULT_API_URL,
        help=(
            "Atomic Memory API URL. Default: $ATOMICMEMORY_API_URL or "
            f"{DEFAULT_API_URL}. Use http://localhost:17350 for a self hosted Open Source Core."
        ),
    )
    parser.add_argument(
        "--mem0-host",
        default=None,
        help="Mem0 API host. Default: the mem0ai package default (Mem0 Platform).",
    )
    parser.add_argument(
        "--checkpoint",
        default=DEFAULT_CHECKPOINT,
        metavar="FILE",
        help=(
            f"Checkpoint file for this migration. Default: ./{DEFAULT_CHECKPOINT}. "
            "Created with owner only permissions. Use a new path for a different migration."
        ),
    )
    parser.add_argument(
        "--page-size",
        type=page_size_arg,
        default=DEFAULT_PAGE_SIZE,
        help=f"Mem0 page size, 1 to {MAX_MEM0_PAGE_SIZE}. Default: {DEFAULT_PAGE_SIZE}.",
    )
    parser.add_argument(
        "--max-retries",
        type=int,
        default=5,
        help=(
            "Retries per read on rate limits, timeouts and server errors, and per write on rate limits "
            "and connections that could not be opened. A write whose outcome is unknown is never "
            "retried. Default: 5."
        ),
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Only print warnings, errors and the final summary.",
    )
    return parser


def validate_args(parser: argparse.ArgumentParser, args: argparse.Namespace) -> None:
    if args.resolve:
        if args.user_ids or args.all_users:
            parser.error("--resolve works from the checkpoint only; do not pass --user-id or --all-users")
        if args.retry_unresolved:
            parser.error("--retry-unresolved applies to a migration run, not to --resolve")
    elif not (args.user_ids or args.all_users):
        parser.error("one of the arguments --user-id --all-users is required")
    if args.retry_with_candidates and not args.retry_unresolved:
        parser.error("--retry-with-candidates only applies with --retry-unresolved")
    if args.confirm and not args.resolve:
        parser.error("--confirm only applies with --resolve")
    if args.retry_unresolved and (args.dry_run or args.export_only):
        parser.error("--retry-unresolved cannot be combined with --dry-run or --export-only")
    if args.assign_user_id is not None and not args.all_users:
        parser.error("--assign-user-id only applies with --all-users")
    if args.assign_user_id is not None and not args.assign_user_id.strip():
        parser.error("--assign-user-id needs a non empty user id")


# ---------------------------------------------------------------------------
# Output helpers
# ---------------------------------------------------------------------------


class Reporter:
    """Writes progress to stderr and redacts secrets from every line."""

    def __init__(self, secrets: Iterable[str | None], quiet: bool = False, stream: TextIO | None = None):
        self._secrets = [s for s in secrets if s]
        self._quiet = quiet
        self._stream = stream if stream is not None else sys.stderr

    def redact(self, text: str) -> str:
        for secret in self._secrets:
            text = text.replace(secret, "***")
        return text

    def info(self, message: str) -> None:
        if not self._quiet:
            print(self.redact(message), file=self._stream, flush=True)

    def warn(self, message: str) -> None:
        print(self.redact(f"warning: {message}"), file=self._stream, flush=True)

    def error(self, message: str) -> None:
        print(self.redact(f"error: {message}"), file=self._stream, flush=True)


def describe_error(exc: BaseException) -> str:
    status = error_status(exc)
    prefix = f"{type(exc).__name__}"
    if status is not None:
        prefix += f" (HTTP {status})"
    message = str(exc).strip().splitlines()[0] if str(exc).strip() else ""
    return f"{prefix}: {message[:300]}" if message else prefix


def installed_package_version(name: str) -> str | None:
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return None


def check_versions(reporter: Reporter, installed_version: Callable[[str], str | None]) -> None:
    """Warn once when the installed SDKs differ from the tested versions. Never refuses."""
    differences = []
    for package, tested in TESTED_VERSIONS.items():
        installed = installed_version(package)
        if installed is not None and installed != tested:
            differences.append(f"{package} {installed} (tested with {tested})")
    if differences:
        tested_list = " ".join(f"{package}=={version}" for package, version in TESTED_VERSIONS.items())
        reporter.warn(
            f"installed {', '.join(differences)}. This script is tested with {tested_list}; "
            "it will run, but check the results with a dry run first."
        )


# ---------------------------------------------------------------------------
# Retries
# ---------------------------------------------------------------------------


def error_status(exc: BaseException) -> int | None:
    """Best effort HTTP status for errors raised by mem0ai, atomicmemory or httpx."""
    status = getattr(exc, "status_code", None)
    if isinstance(status, int):
        return status
    debug_info = getattr(exc, "debug_info", None)
    if isinstance(debug_info, dict) and isinstance(debug_info.get("status_code"), int):
        return debug_info["status_code"]
    error_code = getattr(exc, "error_code", None)
    if isinstance(error_code, str) and error_code.startswith("HTTP_"):
        try:
            return int(error_code[5:])
        except ValueError:
            return None
    response = getattr(exc, "response", None)
    status = getattr(response, "status_code", None)
    return status if isinstance(status, int) else None


def retry_after_seconds(exc: BaseException) -> float | None:
    value = getattr(exc, "retry_after_seconds", None)
    if value is None:
        debug_info = getattr(exc, "debug_info", None)
        if isinstance(debug_info, dict):
            value = debug_info.get("retry_after")
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def error_chain(exc: BaseException) -> Iterator[BaseException]:
    """exc and the errors that caused it.

    The atomicmemory SDK wraps a transport failure in NetworkError (cause:
    the httpx error), and its client wraps that in ProviderError.
    """
    seen: set[int] = set()
    current: BaseException | None = exc
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        yield current
        cause = getattr(current, "cause", None)
        # Only explicit causes: an unrelated error that was being handled
        # (__context__) must never make a write look safe to send again.
        current = cause if isinstance(cause, BaseException) else current.__cause__


def chain_class_names(exc: BaseException) -> set[str]:
    return {cls.__name__ for error in error_chain(exc) for cls in type(error).__mro__}


def is_pending(exc: BaseException) -> bool:
    """HTTP 202: Atomic Memory accepted the write but has no final result yet."""
    return type(exc).__name__ == "PendingIngestError" or error_status(exc) == 202


def is_transient(exc: BaseException) -> bool:
    """Read retry policy. Never used for writes."""
    if is_pending(exc):
        return False
    status = error_status(exc)
    if status is not None:
        return status in TRANSIENT_STATUSES
    return bool(chain_class_names(exc) & TRANSIENT_ERROR_NAMES)


def classify_write_error(exc: BaseException) -> str:
    """Write retry policy: "pending", "retry", "failed" or "unknown".

    retry: the write was definitely not accepted (HTTP 429, or the connection
    was never opened). failed: rejected (other 4xx) or invalid input caught
    before sending. unknown: the server may have stored it (5xx, a timeout or
    a transport error after the request was sent, an unreadable response).
    """
    if is_pending(exc):
        return PENDING
    status = error_status(exc)
    if status is not None:
        if status == 429:
            return "retry"
        if 400 <= status < 500:
            return "failed"
        return UNKNOWN
    names = chain_class_names(exc)
    if "RateLimitError" in names or names & NOT_CONNECTED_ERROR_NAMES:
        return "retry"
    if type(exc).__module__.startswith("atomicmemory") and type(exc).__name__ in NOT_SENT_SDK_ERROR_NAMES:
        return "failed"
    return UNKNOWN


def backoff_delay(exc: BaseException, attempt: int, base_delay: float = 1.0, max_delay: float = 60.0) -> float:
    delay = retry_after_seconds(exc)
    if delay is None:
        delay = min(max_delay, base_delay * (2**attempt)) * (0.5 + random.random() / 2)
    return delay


def call_with_retry(
    fn: Callable[[], Any],
    *,
    what: str,
    max_retries: int,
    reporter: Reporter,
    sleep: Callable[[float], None] = time.sleep,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
) -> Any:
    """Run a read, retrying transient failures. Never wrap a write in this."""
    attempt = 0
    while True:
        try:
            return fn()
        except Exception as exc:
            if attempt >= max_retries or not is_transient(exc):
                raise
            delay = backoff_delay(exc, attempt, base_delay, max_delay)
            attempt += 1
            reporter.warn(f"{what} failed with {describe_error(exc)}; retry {attempt}/{max_retries} in {delay:.1f}s")
            sleep(delay)


# ---------------------------------------------------------------------------
# Reading from Mem0
# ---------------------------------------------------------------------------


def page_results(response: Any) -> tuple[list[dict[str, Any]], dict[str, Any] | None]:
    """Normalize a Mem0 list response.

    Current Mem0 returns {"count", "next", "previous", "results"}. Older
    releases return {"results": [...]} or a bare list. Returns the items and
    the envelope dict (None for a bare list).
    """
    if isinstance(response, list):
        return [item for item in response if isinstance(item, dict)], None
    if isinstance(response, dict):
        results = response.get("results") or []
        return [item for item in results if isinstance(item, dict)], response
    raise TypeError(f"unexpected Mem0 response type: {type(response).__name__}")


@dataclass
class ReadTally:
    """What one Mem0 query returned, for the completeness check."""

    read: int = 0
    reported: int | None = None

    @property
    def complete(self) -> bool:
        return self.reported is None or self.read == self.reported


def iter_mem0_memories(
    mem0: Any,
    filters: dict[str, Any],
    *,
    label: str,
    page_size: int,
    max_retries: int,
    reporter: Reporter,
    sleep: Callable[[float], None] = time.sleep,
    include_expired: bool = False,
    tally: ReadTally | None = None,
) -> Iterator[dict[str, Any]]:
    """Yield every Mem0 memory matching filters, following pagination to the end.

    tally receives the number of distinct memories read and the count Mem0
    reported for the query (None when the response carries no count).
    """
    tally = tally if tally is not None else ReadTally()
    extra: dict[str, Any] = {"show_expired": True} if include_expired else {}
    page = 1
    seen: set[str] = set()
    while True:
        response = call_with_retry(
            lambda page=page: mem0.get_all(filters=filters, page=page, page_size=page_size, **extra),
            what=f"Mem0 get_all for {label} page {page}",
            max_retries=max_retries,
            reporter=reporter,
            sleep=sleep,
        )
        items, envelope = page_results(response)
        new_items = 0
        for item in items:
            key = str(item.get("id") or "")
            if key and key in seen:
                continue
            if key:
                seen.add(key)
            new_items += 1
            tally.read += 1
            yield item
        reporter.info(f"  {label}: read page {page} ({len(items)} memories)")
        if envelope is None:
            # A bare list carries no pagination information: it is the full result.
            return
        count = envelope.get("count")
        if isinstance(count, int) and not isinstance(count, bool):
            tally.reported = count
        if "next" in envelope:
            has_more = bool(envelope.get("next"))
        else:
            # Older {"results": [...]} shape: keep going while pages are full.
            has_more = len(items) >= page_size
        if isinstance(count, int) and tally.read >= count:
            has_more = False
        if not items or new_items == 0:
            # Guard against a server that ignores the page parameter.
            has_more = False
        if not has_more:
            return
        page += 1


# ---------------------------------------------------------------------------
# Mapping a Mem0 memory to an Atomic Memory ingest
# ---------------------------------------------------------------------------


def memory_text(item: dict[str, Any]) -> str:
    """The Mem0 memory text with leading and trailing whitespace trimmed."""
    text = item.get("memory")
    if not isinstance(text, str) or not text.strip():
        data = item.get("data")
        text = data.get("memory") if isinstance(data, dict) else None
    return text.strip() if isinstance(text, str) else ""


def mem0_key(item: dict[str, Any], user_id: str) -> str:
    """Stable id for the checkpoint: the Mem0 id, or a content hash if absent."""
    if item.get("id"):
        return str(item["id"])
    digest = hashlib.sha256(f"{user_id}\n{memory_text(item)}".encode()).hexdigest()
    return f"sha256:{digest}"


def build_metadata(item: dict[str, Any], reporter: Reporter | None = None) -> dict[str, Any]:
    """Mem0 fields kept on the Atomic Memory memory (verbatim mode only).

    Every key is prefixed with mem0_ so it cannot collide with keys that
    Atomic Memory reserves or sets itself.
    """
    run_id = item.get("run_id") or item.get("session_id")
    candidates = {
        "migrated_from": "mem0",
        "mem0_id": item.get("id"),
        "mem0_user_id": item.get("user_id"),
        "mem0_agent_id": item.get("agent_id"),
        "mem0_app_id": item.get("app_id"),
        "mem0_run_id": run_id,
        "mem0_created_at": item.get("created_at"),
        "mem0_updated_at": item.get("updated_at"),
        "mem0_expiration_date": item.get("expiration_date"),
        "mem0_categories": item.get("categories") or None,
        "mem0_metadata": item.get("metadata") or None,
        "mem0_replaced_by": item.get("replaced_by"),
        "mem0_synthesized": item.get("synthesized"),
    }
    # structured_attributes (date parts such as year, month, day_of_week) is not copied.
    metadata = {key: value for key, value in candidates.items() if value is not None}
    if metadata_size(metadata) > MAX_METADATA_BYTES and "mem0_metadata" in metadata:
        del metadata["mem0_metadata"]
        metadata["mem0_metadata_dropped"] = True
        if reporter is not None:
            reporter.warn(f"Mem0 memory {item.get('id')}: metadata over 32 KB, mem0_metadata not copied")
    return metadata


def metadata_size(metadata: dict[str, Any]) -> int:
    return len(json.dumps(metadata, default=str).encode("utf-8"))


def build_ingest(
    item: dict[str, Any], user_id: str, *, reconcile: bool, reporter: Reporter | None = None
) -> dict[str, Any]:
    """The payload passed to atomicmemory MemoryClient.ingest()."""
    content = memory_text(item)
    base: dict[str, Any] = {
        "content": content,
        "scope": {"user": user_id},
        "provenance": {"source": PROVENANCE_SOURCE},
        "content_class": CONTENT_CLASS,
    }
    if reconcile:
        return {"mode": "text", **base}
    metadata = build_metadata(item, reporter)
    # Open Source Core can use externalId as an extra guard against storing the
    # same verbatim write twice. The script does not depend on it: the
    # checkpoint and the write outcome handling are what prevent duplicates.
    metadata["externalId"] = f"mem0:{mem0_key(item, user_id)}"
    return {"mode": "verbatim", **base, "metadata": metadata}




def content_sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# Private files
# ---------------------------------------------------------------------------


class SetupError(Exception):
    """A problem found before anything was read or written. Exit code 2."""


def make_private(path: str, reporter: Reporter | None) -> None:
    """Best effort chmod 600. Permission bits are not enforced the same way on Windows."""
    try:
        os.chmod(path, PRIVATE_FILE_MODE)
    except OSError as exc:
        if reporter is not None:
            reporter.warn(f"could not restrict {path} to owner only permissions: {describe_error(exc)}")


def open_private(path: str, *, exclusive: bool, reporter: Reporter | None) -> TextIO:
    """Open path for writing with mode 600, never relying on the umask.

    exclusive: create a new file and fail if it exists. Otherwise append,
    creating the file if needed.
    """
    flags = os.O_WRONLY | os.O_CREAT
    flags |= os.O_EXCL if exclusive else os.O_APPEND
    fd = os.open(path, flags, PRIVATE_FILE_MODE)
    try:
        make_private(path, reporter)
        return os.fdopen(fd, "w" if exclusive else "a", encoding="utf-8")
    except BaseException:
        os.close(fd)
        raise


def sync_close(handle: TextIO) -> None:
    handle.flush()
    os.fsync(handle.fileno())
    handle.close()


def fsync_directory(path: str) -> None:
    """Best effort: make a new or renamed directory entry survive a power loss (not possible on Windows)."""
    if os.name == "nt":
        return
    try:
        fd = os.open(os.path.dirname(os.path.abspath(path)), os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(fd)
    except OSError:
        pass
    finally:
        os.close(fd)


_lock_warning_given = False


def lock_exclusive(fd: int, path: str, reporter: Reporter | None) -> None:
    """Take a non blocking exclusive lock on an open checkpoint, held until the fd is closed.

    Raises SetupError when another run holds it.
    """
    global _lock_warning_given
    try:
        import fcntl
    except ImportError:
        fcntl = None  # type: ignore[assignment]
    try:
        if fcntl is not None:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return
        import msvcrt

        os.lseek(fd, 0, os.SEEK_SET)
        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        return
    except ImportError:
        if reporter is not None and not _lock_warning_given:
            _lock_warning_given = True
            reporter.warn(
                "this platform has no file locking, so the script cannot stop two runs from using "
                f"{path} at the same time; run only one at a time"
            )
        return
    except OSError as exc:
        raise SetupError(
            f"checkpoint {path} is in use by another run of this script (it is locked). Nothing was read or "
            "written. Wait for that run to finish; two runs on one checkpoint could send the same memory twice."
        ) from exc


# ---------------------------------------------------------------------------
# Checkpoint
# ---------------------------------------------------------------------------


def show(value: Any) -> str:
    return "(none)" if value is None else repr(value)


def mismatch_message(path: str, what: str, recorded: Any, current: Any) -> str:
    return (
        f"checkpoint {path} belongs to a different migration: {what} is {show(recorded)} in the checkpoint "
        f"but {show(current)} for this run. Nothing was read or written. Rerun with the original settings, "
        "or pass a new --checkpoint path for a different migration. Note that a new checkpoint against a "
        "project that already holds these memories writes them again."
    )


def parse_record(raw: bytes) -> dict[str, Any] | None:
    try:
        record = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None
    return record if isinstance(record, dict) else None


def no_header_error(path: str) -> SetupError:
    return SetupError(
        f"checkpoint {path} has no migration header: it was written by an earlier version of this "
        "script or is not a checkpoint, so the project it was written to cannot be verified. "
        "Nothing was read or written. Keep it as the record of that migration and pass a new "
        "--checkpoint path; a new checkpoint against a project that already holds these memories "
        "writes them again."
    )


class Checkpoint:
    """Append only JSONL log of one migration.

    The first line is a header that binds the file to one Mem0 account, one
    Atomic Memory destination, one mode and one --assign-user-id. Every later
    line records the outcome of one Mem0 memory (the last line for an id
    wins) or a binding update. No line holds an API key or anything derived
    from one, and no memory text: only its SHA-256.
    """

    def __init__(self, path: str):
        self.path = path
        self.header: dict[str, Any] | None = None
        self.assign_user_id: str | None = None
        self.migrated: dict[str, dict[str, Any]] = {}
        self.unresolved: dict[str, dict[str, Any]] = {}
        self._handle: TextIO | None = None

    @property
    def exists(self) -> bool:
        return self.header is not None

    @classmethod
    def read(cls, path: str, reporter: Reporter | None = None) -> Checkpoint:
        """Read the checkpoint without changing it.

        An incomplete last record (no line break, does not parse) is ignored,
        with a warning when reporter is given. A damaged line elsewhere raises
        SetupError.
        """
        if not os.path.exists(path):
            return cls(path)
        with open(path, "rb") as handle:
            data = handle.read()
        checkpoint, repair = cls.parse(path, data)
        if repair is not None and repair[0] == "truncate" and reporter is not None:
            reporter.warn(
                f"the last record of checkpoint {path} is incomplete, left by an interrupted run. "
                "This read only run ignores it and does not change the file; the next migration run removes it."
            )
        return checkpoint

    @classmethod
    def parse(cls, path: str, data: bytes) -> tuple[Checkpoint, tuple[str, int] | None]:
        """Parse checkpoint bytes. Returns the checkpoint and the tail repair a writer must make first.

        Repair ("newline", 0): the last record is complete but has no line
        break. ("truncate", offset): the last record is incomplete and the file
        must be cut back to offset, the end of the last complete line.
        """
        checkpoint = cls(path)
        parts = data.split(b"\n")
        complete, fragment = parts[:-1], parts[-1]
        end_of_complete = len(data) - len(fragment)
        repair: tuple[str, int] | None = None

        records: list[tuple[int, dict[str, Any]]] = []
        for number, raw in enumerate(complete, start=1):
            if not raw.strip():
                continue
            record = parse_record(raw)
            if record is None and not records:
                raise no_header_error(path)
            if record is None:
                raise SetupError(
                    f"checkpoint {path} line {number} is not a complete record. Nothing was read or written. "
                    "If the line holds two records run together, restoring the line break between them repairs "
                    "it. Otherwise the line may describe a write that was sent: check that memory in Atomic "
                    "Memory before you remove the line."
                )
            records.append((number, record))
        if fragment.strip():
            record = parse_record(fragment)
            if record is not None:
                records.append((len(complete) + 1, record))
                repair = ("newline", 0)
            elif not records:
                if fragment.strip().startswith(b'{"type": "header"'):
                    raise SetupError(
                        f"checkpoint {path} holds only an incomplete header, left by a run that was interrupted "
                        "while creating it. Nothing had been sent. Delete the file and run again."
                    )
                raise no_header_error(path)
            else:
                # Safe to discard: every write is recorded and fsynced before its request is sent.
                # A torn "sending" record means the request never left; a torn outcome record leaves
                # its complete "sending" record in place, so the memory still loads as unresolved.
                repair = ("truncate", end_of_complete)
        if not records:
            return checkpoint, repair

        first = records[0][1]
        if first.get("type") != "header":
            raise no_header_error(path)
        if first.get("format") != CHECKPOINT_FORMAT:
            raise SetupError(
                f"checkpoint {path} has format {first.get('format')!r}; this script reads format "
                f"{CHECKPOINT_FORMAT}. Nothing was read or written."
            )
        checkpoint.header = first
        checkpoint.assign_user_id = first.get("assign_user_id")
        for _, record in records[1:]:
            checkpoint.apply(record)
        return checkpoint, repair

    def apply(self, record: dict[str, Any]) -> None:
        if record.get("type") == "binding":
            if "assign_user_id" in record:
                self.assign_user_id = record["assign_user_id"]
            return
        key = str(record.get("mem0_id") or "")
        status = record.get("status")
        if not key:
            return
        if status == MIGRATED:
            self.migrated[key] = record
            self.unresolved.pop(key, None)
        elif key in self.migrated:
            return
        elif status in UNRESOLVED_STATUSES:
            self.unresolved[key] = record
        elif status == FAILED:
            self.unresolved.pop(key, None)

    @classmethod
    def open_for_writing(cls, path: str, reporter: Reporter | None) -> Checkpoint:
        """Lock the checkpoint for this run, repair an interrupted tail, then read it.

        Creates an empty file (mode 600) when there is none. The lock is held
        until close(). The returned state is what a fresh read of the repaired
        file gives.
        """
        existed = os.path.exists(path)
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, PRIVATE_FILE_MODE)
        try:
            lock_exclusive(fd, path, reporter)
            make_private(path, reporter)
            if not existed:
                fsync_directory(path)
            with open(path, "rb") as handle:
                data = handle.read()
            _, repair = cls.parse(path, data)
            if repair is not None:
                if repair[0] == "newline":
                    os.write(fd, b"\n")
                else:
                    os.ftruncate(fd, repair[1])
                    if reporter is not None:
                        reporter.warn(
                            f"discarded the incomplete last record of checkpoint {path}, left by an interrupted "
                            "run (nothing it describes was lost: its write is still recorded as unresolved, or "
                            "was never sent)"
                        )
                os.fsync(fd)
                with open(path, "rb") as handle:
                    data = handle.read()
            checkpoint, _ = cls.parse(path, data)
            checkpoint._handle = os.fdopen(fd, "a", encoding="utf-8")
        except BaseException:
            os.close(fd)
            raise
        return checkpoint

    def verify(
        self,
        *,
        source: dict[str, Any] | None,
        destination: dict[str, Any],
        compare_project: bool,
        mode: str,
        all_users: bool,
        assign_user_id: str | None,
    ) -> bool:
        """Raise SetupError when this run does not match the header.

        source None skips the source check (--resolve does not read Mem0).
        compare_project False compares only the API URL of the destination.
        Returns True when the run sets --assign-user-id for the first time,
        which the caller records with add_binding.
        """
        header = self.header or {}
        if source is not None:
            recorded_source = header.get("source") or {}
            for name in ("host", "org_id", "project_id"):
                if recorded_source.get(name) != source.get(name):
                    raise SetupError(
                        mismatch_message(self.path, f"Mem0 {name}", recorded_source.get(name), source.get(name))
                    )
        recorded_destination = header.get("destination") or {}
        names = ("api_url", "project_id", "org_id") if compare_project else ("api_url",)
        for name in names:
            if recorded_destination.get(name) != destination.get(name):
                raise SetupError(
                    mismatch_message(
                        self.path, f"Atomic Memory {name}", recorded_destination.get(name), destination.get(name)
                    )
                )
        if header.get("mode") != mode:
            raise SetupError(mismatch_message(self.path, "mode", header.get("mode"), mode))
        if not all_users:
            return False
        if self.assign_user_id is None:
            return assign_user_id is not None
        if assign_user_id != self.assign_user_id:
            raise SetupError(mismatch_message(self.path, "--assign-user-id", self.assign_user_id, assign_user_id))
        return False

    def _append(self, record: dict[str, Any]) -> None:
        if self._handle is None:
            raise RuntimeError("checkpoint is not open for writing")
        self._handle.write(json.dumps(record) + "\n")
        self._handle.flush()
        os.fsync(self._handle.fileno())

    def create(
        self,
        *,
        source: dict[str, Any],
        destination: dict[str, Any],
        mode: str,
        assign_user_id: str | None,
    ) -> None:
        header = {
            "type": "header",
            "format": CHECKPOINT_FORMAT,
            "source": source,
            "destination": destination,
            "mode": mode,
            "assign_user_id": assign_user_id,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        self._append(header)
        self.header = header
        self.assign_user_id = assign_user_id

    def add_binding(self, assign_user_id: str) -> None:
        self._append(
            {"type": "binding", "assign_user_id": assign_user_id, "at": datetime.now(timezone.utc).isoformat()}
        )
        self.assign_user_id = assign_user_id

    def record(
        self,
        key: str,
        user_id: str,
        status: str,
        atomic_ids: list[str],
        sha256: str,
        resolved_by: str | None = None,
    ) -> None:
        line: dict[str, Any] = {
            "mem0_id": key,
            "user_id": user_id,
            "status": status,
            "atomic_memory_ids": atomic_ids,
            "content_sha256": sha256,
            "at": datetime.now(timezone.utc).isoformat(),
        }
        if resolved_by is not None:
            line["resolved_by"] = resolved_by
        self._append(line)
        if status == MIGRATED:
            self.migrated[key] = line
            self.unresolved.pop(key, None)
        elif status == FAILED:
            self.unresolved.pop(key, None)
        else:
            self.unresolved[key] = line

    def unresolved_counts(self) -> tuple[int, int]:
        """(pending, unknown). An attempt never settled (status sending) counts as unknown."""
        statuses = [record.get("status") for record in self.unresolved.values()]
        pending = statuses.count(PENDING)
        return pending, len(statuses) - pending

    def close(self) -> None:
        if self._handle is not None:
            self._handle.close()
            self._handle = None


# ---------------------------------------------------------------------------
# Source and destination identity
# ---------------------------------------------------------------------------


def normalize_url(url: str) -> str:
    """Scheme, host, port and path of a URL, lowercased, without credentials or query."""
    parts = urlsplit(url.strip())
    host = parts.hostname or ""
    if ":" in host:
        host = f"[{host}]"
    try:
        port = parts.port
    except ValueError:
        port = None
    netloc = f"{host}:{port}" if port else host
    return urlunsplit((parts.scheme.lower(), netloc, parts.path.rstrip("/"), "", ""))


def source_identity(mem0: Any, host_arg: str | None, reporter: Reporter) -> dict[str, Any]:
    """The Mem0 host, plus the org and project the mem0ai client learned when it checked the key."""
    host = getattr(mem0, "host", None)
    host = host if isinstance(host, str) and host else (host_arg or DEFAULT_MEM0_HOST)
    org_id = getattr(mem0, "org_id", None)
    project_id = getattr(mem0, "project_id", None)
    identity = {
        "host": normalize_url(host),
        "org_id": org_id if isinstance(org_id, str) and org_id else None,
        "project_id": project_id if isinstance(project_id, str) and project_id else None,
    }
    if identity["org_id"] is None or identity["project_id"] is None:
        reporter.warn(
            "the Mem0 organization and project for this key could not be identified, "
            "so the checkpoint is bound to the Mem0 host only"
        )
    return identity


class WhoamiError(Exception):
    def __init__(self, status: int):
        super().__init__(f"HTTP {status} from {WHOAMI_PATH}")
        self.status_code = status


def fetch_whoami(api_url: str, api_key: str) -> dict[str, Any] | None:
    """GET /v1/whoami with the header the atomicmemory SDK sends. None on 404."""
    import httpx

    response = httpx.get(
        f"{api_url.strip().rstrip('/')}{WHOAMI_PATH}",
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
        timeout=30.0,
    )
    if response.status_code == 404:
        return None
    if response.status_code >= 400:
        raise WhoamiError(response.status_code)
    body = response.json()
    if not isinstance(body, dict):
        raise ValueError(f"unexpected {WHOAMI_PATH} response")
    return body


def destination_identity(
    api_url: str,
    api_key: str,
    *,
    whoami: Callable[[str, str], dict[str, Any] | None],
    max_retries: int,
    reporter: Reporter,
    sleep: Callable[[float], None],
) -> dict[str, Any]:
    """The API URL plus the project and org the key belongs to, or SetupError."""
    url = normalize_url(api_url)
    try:
        info = call_with_retry(
            lambda: whoami(api_url, api_key),
            what=f"Atomic Memory {WHOAMI_PATH}",
            max_retries=max_retries,
            reporter=reporter,
            sleep=sleep,
        )
    except Exception as exc:
        raise SetupError(
            f"could not verify the Atomic Memory project behind ATOMICMEMORY_API_KEY at {api_url}: "
            f"{describe_error(exc)}. Nothing was read or written."
        ) from exc
    if info is None:
        reporter.warn(
            f"{api_url} has no {WHOAMI_PATH} (self hosted Open Source Core or an older deployment), "
            "so the destination project could not be identified; the checkpoint is bound to the API URL only"
        )
        return {"api_url": url, "project_id": None, "org_id": None}
    project_id = info.get("project_id")
    org_id = info.get("org_id")
    if not isinstance(project_id, str) or not project_id:
        raise SetupError(f"{api_url}{WHOAMI_PATH} returned no project_id. Nothing was read or written.")
    org_id = org_id if isinstance(org_id, str) and org_id else None
    reporter.info(f"Atomic Memory project {project_id} (org {org_id or 'unknown'}) at {url}")
    return {"api_url": url, "project_id": project_id, "org_id": org_id}


# ---------------------------------------------------------------------------
# Export
# ---------------------------------------------------------------------------


def check_export_target(path: str) -> None:
    if os.path.lexists(path):
        raise SetupError(f"{path} already exists. Nothing was read. The script never overwrites an export.")
    partial = path + PARTIAL_SUFFIX
    if os.path.lexists(partial):
        raise SetupError(
            f"{partial} exists, left by an export that did not finish. Nothing was read. "
            "Remove it (it holds customer memory text) and run the export again."
        )


def promote_export(partial: str, path: str) -> None:
    """Give the finished export its final name without ever replacing an existing file."""
    try:
        os.link(partial, path)
    except FileExistsError:
        raise
    except (OSError, AttributeError, NotImplementedError):
        # No hard links here (some file systems and platforms): copy into a new file instead.
        with open(partial, encoding="utf-8") as source:
            target = open_private(path, exclusive=True, reporter=None)
            try:
                shutil.copyfileobj(source, target)
            finally:
                sync_close(target)
    os.unlink(partial)
    fsync_directory(path)


# ---------------------------------------------------------------------------
# Migration
# ---------------------------------------------------------------------------


class StopMigration(Exception):
    """A write had an unknown outcome. No further writes are sent in this run."""

    def __init__(self, key: str, user_id: str, cause: BaseException):
        super().__init__(key)
        self.key = key
        self.user_id = user_id
        self.cause = cause


@dataclass
class UserStats:
    read: int = 0
    migrated: int = 0
    pending: int = 0
    unknown: int = 0
    skipped_existing: int = 0
    skipped_unresolved: int = 0
    skipped_empty: int = 0
    skipped_no_user: int = 0
    failed: int = 0
    read_failed: bool = False


@dataclass
class Summary:
    users: dict[str, UserStats] = field(default_factory=dict)
    # Memories with no Mem0 user_id (--all-users only), None if there were none.
    no_user: UserStats | None = None
    # Atomic Memory user scope given with --assign-user-id, if any.
    assigned_user_id: str | None = None
    # Queries where the number read differed from the count Mem0 reported.
    incomplete_reads: int = 0
    # Unresolved writes that --resolve or --retry-unresolved could not look up.
    lookup_errors: int = 0
    # --confirm pairs that failed a check.
    confirm_errors: int = 0

    def all_stats(self) -> list[UserStats]:
        return [*self.users.values(), *([self.no_user] if self.no_user is not None else [])]

    def total(self, name: str) -> int:
        return sum(int(getattr(stats, name)) for stats in self.all_stats())

    @property
    def failed(self) -> int:
        return (
            self.total("failed")
            + self.total("read_failed")
            + self.incomplete_reads
            + self.lookup_errors
            + self.confirm_errors
        )


def check_complete(tally: ReadTally, label: str, summary: Summary, reporter: Reporter) -> None:
    if tally.complete:
        return
    summary.incomplete_reads += 1
    reporter.warn(
        f"{label}: read {tally.read} memories but Mem0 reported {tally.reported} for the query. "
        "Some memories may have been missed (or were added or deleted during the run); re-run to check."
    )


def process_items(
    items: Iterable[dict[str, Any]],
    *,
    target_user: str,
    export_user_id: str | None,
    stats: UserStats,
    atomic: Any | None,
    checkpoint: Checkpoint | None,
    reconcile: bool,
    dry_run: bool,
    retry_keys: set[str],
    export_file: TextIO | None,
    max_retries: int,
    reporter: Reporter,
    sleep: Callable[[float], None],
) -> None:
    """Export, count or write each memory under the Atomic Memory user target_user.

    retry_keys: unresolved Mem0 ids that --retry-unresolved looked up without
    finding them. Only these unresolved memories are sent again.
    """
    for item in items:
        stats.read += 1
        if export_file is not None:
            export_file.write(json.dumps({"user_id": export_user_id, "memory": item}, default=str) + "\n")
            continue
        if not memory_text(item):
            stats.skipped_empty += 1
            continue
        key = mem0_key(item, target_user)
        if checkpoint is not None and key in checkpoint.migrated:
            stats.skipped_existing += 1
            continue
        if checkpoint is not None and key in checkpoint.unresolved:
            if key not in retry_keys or dry_run:
                # Never replayed without --retry-unresolved: the first write may still land.
                stats.skipped_unresolved += 1
                continue
            reporter.warn(
                f"Mem0 memory {key}: sending again (--retry-unresolved); if the earlier write "
                f"lands later, user {target_user!r} holds this memory twice"
            )
        if dry_run:
            continue
        write_one(atomic, item, key, target_user, stats, checkpoint, reconcile, max_retries, reporter, sleep)
        done = stats.migrated + stats.pending + stats.unknown + stats.failed
        if done and done % 50 == 0:
            reporter.info(f"  user {target_user}: {done} written so far ({stats.failed} failed)")


def report_stats(label: str, stats: UserStats, reporter: Reporter) -> None:
    skipped = stats.skipped_existing + stats.skipped_unresolved + stats.skipped_empty + stats.skipped_no_user
    reporter.info(
        f"  {label}: read {stats.read}, migrated {stats.migrated}, pending {stats.pending}, "
        f"unknown {stats.unknown}, skipped {skipped}, failed {stats.failed}"
    )


def migrate(
    *,
    mem0: Any,
    atomic: Any | None,
    user_ids: list[str] | None,
    checkpoint: Checkpoint | None,
    reconcile: bool,
    dry_run: bool,
    export_file: TextIO | None,
    page_size: int,
    max_retries: int,
    reporter: Reporter,
    sleep: Callable[[float], None] = time.sleep,
    summary: Summary | None = None,
    include_expired: bool = False,
    assign_user_id: str | None = None,
    retry_keys: set[str] | None = None,
) -> Summary:
    """Migrate the given Mem0 users, or every memory the key can see when user_ids is None.

    Raises StopMigration after recording a write whose outcome is unknown.
    """
    summary = summary if summary is not None else Summary()
    common = {
        "atomic": atomic,
        "checkpoint": checkpoint,
        "reconcile": reconcile,
        "dry_run": dry_run,
        "retry_keys": retry_keys if retry_keys is not None else set(),
        "export_file": export_file,
        "max_retries": max_retries,
        "reporter": reporter,
        "sleep": sleep,
    }
    read_options = {
        "page_size": page_size,
        "max_retries": max_retries,
        "reporter": reporter,
        "sleep": sleep,
        "include_expired": include_expired,
    }
    if user_ids is None:
        migrate_all(mem0=mem0, summary=summary, assign_user_id=assign_user_id, common=common, read_options=read_options)
        return summary
    for index, user_id in enumerate(user_ids, start=1):
        stats = summary.users.setdefault(user_id, UserStats())
        reporter.info(f"[{index}/{len(user_ids)}] user {user_id}")
        tally = ReadTally()
        try:
            items = iter_mem0_memories(mem0, {"user_id": user_id}, label=f"user {user_id}", tally=tally, **read_options)
            process_items(items, target_user=user_id, export_user_id=user_id, stats=stats, **common)
        except StopMigration:
            report_stats(f"user {user_id}", stats, reporter)
            raise
        except Exception as exc:
            stats.read_failed = True
            reporter.error(f"reading Mem0 user {user_id!r} failed: {describe_error(exc)}")
        else:
            check_complete(tally, f"user {user_id}", summary, reporter)
        report_stats(f"user {user_id}", stats, reporter)
    return summary


def migrate_all(
    *,
    mem0: Any,
    summary: Summary,
    assign_user_id: str | None,
    common: dict[str, Any],
    read_options: dict[str, Any],
) -> None:
    """Read every memory the key can see in one paginated query, then group by user_id."""
    reporter: Reporter = common["reporter"]
    summary.assigned_user_id = assign_user_id
    tally = ReadTally()
    by_user: dict[str, list[dict[str, Any]]] = {}
    no_user: list[dict[str, Any]] = []
    reporter.info(f"Reading every Mem0 memory the key can see, filters {json.dumps(ALL_MEMORIES_FILTER)}")
    export_file = common["export_file"]
    try:
        for item in iter_mem0_memories(mem0, ALL_MEMORIES_FILTER, label="all memories", tally=tally, **read_options):
            user_id = item.get("user_id")
            if isinstance(user_id, str) and user_id.strip():
                by_user.setdefault(user_id, []).append(item)
            else:
                no_user.append(item)
    except Exception as exc:
        # Nothing is written from a partial read; the next run reads everything again.
        summary.no_user = UserStats(read_failed=True)
        verb = "the export is incomplete" if export_file is not None else "nothing was migrated"
        reporter.error(f"reading Mem0 memories failed, {verb}: {describe_error(exc)}")
        if export_file is not None:
            # Keep what was read in the .partial file, clearly marked incomplete.
            for user_id in sorted(by_user):
                stats = summary.users.setdefault(user_id, UserStats())
                process_items(by_user[user_id], target_user=user_id, export_user_id=user_id, stats=stats, **common)
            if no_user:
                process_items(no_user, target_user="", export_user_id=None, stats=summary.no_user, **common)
        return
    check_complete(tally, "all memories", summary, reporter)
    reported = "no count" if tally.reported is None else f"Mem0 reports {tally.reported}"
    reporter.info(
        f"Read {tally.read} Mem0 memories ({reported}): "
        f"{tally.read - len(no_user)} under {len(by_user)} users, {len(no_user)} without a user_id"
    )

    user_ids = sorted(by_user)
    for index, user_id in enumerate(user_ids, start=1):
        stats = summary.users.setdefault(user_id, UserStats())
        reporter.info(f"[{index}/{len(user_ids)}] user {user_id}")
        try:
            process_items(by_user[user_id], target_user=user_id, export_user_id=user_id, stats=stats, **common)
        finally:
            report_stats(f"user {user_id}", stats, reporter)

    if not no_user:
        return
    stats = summary.no_user = UserStats()
    if export_file is not None or assign_user_id:
        target = assign_user_id or ""
        reporter.info(f"{NO_USER_LABEL}: {len(no_user)} memories" + (f", as user {target}" if target else ""))
        try:
            process_items(no_user, target_user=target, export_user_id=None, stats=stats, **common)
        finally:
            report_stats(NO_USER_LABEL, stats, reporter)
        return
    stats.read = stats.skipped_no_user = len(no_user)
    verb = "will not be migrated" if common["dry_run"] else "were not migrated"
    reporter.warn(
        f"{len(no_user)} Mem0 memories have no user_id and {verb}. "
        "Pass --assign-user-id ID to migrate them under one Atomic Memory user scope, "
        "or --export-only FILE to keep a copy."
    )


def write_one(
    atomic: Any,
    item: dict[str, Any],
    key: str,
    user_id: str,
    stats: UserStats,
    checkpoint: Checkpoint | None,
    reconcile: bool,
    max_retries: int,
    reporter: Reporter,
    sleep: Callable[[float], None],
) -> None:
    """Send one memory, with the write retry policy (see classify_write_error).

    A write is sent again only when it was definitely not accepted. Pending
    and unknown outcomes are recorded as unresolved; an unknown outcome
    raises StopMigration so no further writes are sent.
    """
    payload = build_ingest(item, user_id, reconcile=reconcile, reporter=reporter)
    sha256 = content_sha256(payload["content"])
    if checkpoint is not None:
        # Write ahead: record and fsync the attempt before the request leaves.
        # If the process dies at any point after this line, the memory loads as
        # unresolved and is never sent again by a normal run. If it dies while
        # writing this line, the torn line is ignored and nothing was sent yet.
        checkpoint.record(key, user_id, SENDING, [], sha256)
    attempt = 0
    while True:
        try:
            result = atomic.ingest(payload)
            break
        except KeyboardInterrupt:
            # The request may have reached the server: never resend it automatically.
            stats.unknown += 1
            if checkpoint is not None:
                checkpoint.record(key, user_id, UNKNOWN, [], sha256)
            raise
        except Exception as exc:
            kind = classify_write_error(exc)
            if kind == "retry" and attempt < max_retries:
                delay = backoff_delay(exc, attempt)
                attempt += 1
                reporter.warn(
                    f"Atomic Memory ingest of Mem0 memory {key} was not accepted ({describe_error(exc)}); "
                    f"retry {attempt}/{max_retries} in {delay:.1f}s"
                )
                sleep(delay)
                continue
            if kind == PENDING:
                stats.pending += 1
                if checkpoint is not None:
                    checkpoint.record(key, user_id, PENDING, [], sha256)
                reporter.warn(
                    f"Mem0 memory {key}: accepted by Atomic Memory with no final result yet (pending). "
                    "It is not counted as migrated and is not sent again; see --resolve"
                )
                return
            if kind == UNKNOWN:
                stats.unknown += 1
                if checkpoint is not None:
                    checkpoint.record(key, user_id, UNKNOWN, [], sha256)
                raise StopMigration(key, user_id, exc) from exc
            # Definitely not accepted: settle the attempt so a later run may send it again.
            stats.failed += 1
            if checkpoint is not None:
                checkpoint.record(key, user_id, FAILED, [], sha256)
            reporter.error(f"Mem0 memory {key} for user {user_id!r} failed: {describe_error(exc)}")
            return
    atomic_ids = list(getattr(result, "created", []) or []) + list(getattr(result, "updated", []) or [])
    stats.migrated += 1
    if checkpoint is not None:
        checkpoint.record(key, user_id, MIGRATED, atomic_ids, sha256)


# ---------------------------------------------------------------------------
# Resolving unresolved writes
# ---------------------------------------------------------------------------


def iter_destination_memories(
    atomic: Any, user_id: str, *, max_retries: int, reporter: Reporter, sleep: Callable[[float], None]
) -> Iterator[Any]:
    """Every Atomic Memory memory in one user scope, all pages, with its stored metadata.

    Uses the atomicmemory namespace handle: MemoryClient.list keeps only
    importance and episode_id in metadata, the handle returns it as stored.
    """
    from atomicmemory.providers.atomicmemory.handle import UserScope

    handle = getattr(atomic, "atomicmemory", None)
    if handle is None:
        raise RuntimeError("the Atomic Memory client has no atomicmemory handle to list memories with")
    scope = UserScope(user_id=user_id)
    offset = 0
    while True:
        page = call_with_retry(
            lambda offset=offset: handle.list(scope, {"limit": RESOLVE_PAGE_SIZE, "offset": offset}),
            what=f"Atomic Memory list for user {user_id} offset {offset}",
            max_retries=max_retries,
            reporter=reporter,
            sleep=sleep,
        )
        memories = list(page.memories or [])
        yield from memories
        if not memories or page.cursor is None:
            return
        offset = int(page.cursor)


def find_by_mem0_id(key: str, listed: list[Any]) -> Any | None:
    """The listed memory whose metadata carries this Mem0 id: the only automatic confirmation."""
    for memory in listed:
        metadata = getattr(memory, "metadata", None) or {}
        if metadata.get("mem0_id") == key or metadata.get("externalId") == f"mem0:{key}":
            return memory
    return None


def content_candidates(record: dict[str, Any], listed: list[Any], claimed: set[str]) -> list[Any]:
    """Listed memories with the same text and no Mem0 id.

    Only candidates: identical text can predate this migration, so a match is
    never taken as proof that the write landed.
    """
    wanted = record.get("content_sha256")
    if not wanted:
        return []
    candidates = []
    for memory in listed:
        metadata = getattr(memory, "metadata", None) or {}
        if metadata.get("mem0_id") or metadata.get("externalId") or str(memory.id) in claimed:
            continue  # carries a Mem0 id, or already assigned to a migrated record
        if content_sha256(getattr(memory, "content", "") or "") == wanted:
            candidates.append(memory)
    return candidates


def claimed_atomic_ids(checkpoint: Checkpoint) -> set[str]:
    return {
        str(atomic_id) for record in checkpoint.migrated.values() for atomic_id in record.get("atomic_memory_ids") or []
    }


def resolve_unresolved(
    checkpoint: Checkpoint,
    atomic: Any,
    *,
    reconcile: bool,
    summary: Summary,
    max_retries: int,
    reporter: Reporter,
    sleep: Callable[[float], None],
    include_candidates: bool = False,
) -> tuple[int, set[str]]:
    """Look up every unresolved write in Atomic Memory.

    Confirms a write only when a listed memory carries its Mem0 id in
    metadata. A memory with the same text and no Mem0 id is reported as a
    candidate and the write stays unresolved (see --confirm). A memory not
    found now may still land later, so it stays unresolved too.

    Returns the number confirmed and the Mem0 ids that may be sent again:
    looked up with no match and no candidate, plus the ones with candidates
    when include_candidates is set (--retry-with-candidates). In reconcile
    mode that is every unresolved id, since none can be looked up. Ids whose
    lookup failed are never returned.
    """
    if not checkpoint.unresolved:
        reporter.info("No unresolved writes in the checkpoint.")
        return 0, set()
    if reconcile:
        reporter.warn(
            f"{len(checkpoint.unresolved)} unresolved writes were made in reconcile mode. Atomic Memory stores "
            "extracted text and no Mem0 metadata for them, so they cannot be confirmed by lookup. "
            "Check them on the Memories page and confirm the ones you find with --resolve --confirm; "
            "they stay unresolved until then."
        )
        return 0, set(checkpoint.unresolved)
    by_user: dict[str, list[tuple[str, dict[str, Any]]]] = {}
    for key, record in checkpoint.unresolved.items():
        by_user.setdefault(str(record.get("user_id") or ""), []).append((key, record))
    claimed = claimed_atomic_ids(checkpoint)
    confirmed = 0
    not_found: set[str] = set()
    for user_id in sorted(by_user):
        records = by_user[user_id]
        reporter.info(f"Looking up {len(records)} unresolved writes for user {user_id}")
        try:
            listed = list(
                iter_destination_memories(atomic, user_id, max_retries=max_retries, reporter=reporter, sleep=sleep)
            )
        except Exception as exc:
            summary.lookup_errors += len(records)
            reporter.error(f"listing Atomic Memory user {user_id!r} failed: {describe_error(exc)}")
            continue
        for key, record in records:
            memory = find_by_mem0_id(key, listed)
            if memory is not None:
                claimed.add(str(memory.id))
                checkpoint.record(
                    key,
                    user_id,
                    MIGRATED,
                    [str(memory.id)],
                    str(record.get("content_sha256") or ""),
                    resolved_by="metadata",
                )
                confirmed += 1
                reporter.info(f"  {key}: found as {memory.id} (matched by Mem0 id in metadata), marked migrated")
                continue
            candidates = content_candidates(record, listed, claimed)
            if candidates:
                ids = ", ".join(str(c.id) for c in candidates)
                if include_candidates:
                    not_found.add(key)
                    reporter.warn(
                        f"Mem0 memory {key} (user {user_id}): memories with identical text and no Mem0 id "
                        f"({ids}) are taken as different memories (--retry-with-candidates)"
                    )
                    continue
                reporter.warn(
                    f"Mem0 memory {key} (user {user_id}): not confirmed, stays {record.get('status')}. "
                    f"Atomic Memory memories with identical text and no Mem0 id: {ids}. Identical text can "
                    "predate this migration, so this is not proof the write landed. If one of them is this "
                    f"write, run --resolve --confirm {key}=<id>. --retry-unresolved does not send it again "
                    "unless you also pass --retry-with-candidates"
                )
                continue
            not_found.add(key)
            reporter.info(f"  {key}: not found, stays {record.get('status')}")
    return confirmed, not_found


def parse_confirm(value: str) -> tuple[str, str]:
    mem0_id, sep, atomic_id = value.partition("=")
    if not sep or not mem0_id.strip() or not atomic_id.strip():
        raise argparse.ArgumentTypeError("expected MEM0_ID=ATOMIC_MEMORY_ID")
    return mem0_id.strip(), atomic_id.strip()


def confirm_pairs(
    checkpoint: Checkpoint,
    atomic: Any,
    pairs: list[tuple[str, str]],
    *,
    reconcile: bool,
    summary: Summary,
    max_retries: int,
    reporter: Reporter,
    sleep: Callable[[float], None],
) -> int:
    """Mark unresolved writes as migrated on the operator's word, after checking each pair.

    Each pair needs: the Mem0 id unresolved in this checkpoint, the Atomic
    Memory id present in that record's user scope and not assigned to another
    record, and (verbatim mode) the same text hash. A pair that fails a check
    is reported and counted in summary.confirm_errors. Returns the number confirmed.
    """
    claimed = claimed_atomic_ids(checkpoint)
    listings: dict[str, dict[str, Any]] = {}
    confirmed = 0

    def refuse(mem0_id: str, atomic_id: str, reason: str) -> None:
        summary.confirm_errors += 1
        reporter.error(f"--confirm {mem0_id}={atomic_id} refused: {reason}")

    for mem0_id, atomic_id in pairs:
        record = checkpoint.unresolved.get(mem0_id)
        if record is None:
            refuse(mem0_id, atomic_id, "that Mem0 id is not unresolved in this checkpoint")
            continue
        if atomic_id in claimed:
            refuse(mem0_id, atomic_id, "that Atomic Memory id is already assigned to another Mem0 memory")
            continue
        user_id = str(record.get("user_id") or "")
        if user_id not in listings:
            try:
                listings[user_id] = {
                    str(m.id): m
                    for m in iter_destination_memories(
                        atomic, user_id, max_retries=max_retries, reporter=reporter, sleep=sleep
                    )
                }
            except Exception as exc:
                refuse(mem0_id, atomic_id, f"listing user {user_id!r} failed: {describe_error(exc)}")
                continue
        memory = listings[user_id].get(atomic_id)
        if memory is None:
            refuse(mem0_id, atomic_id, f"no memory with that id in user scope {user_id!r}")
            continue
        if not reconcile and content_sha256(getattr(memory, "content", "") or "") != record.get("content_sha256"):
            refuse(mem0_id, atomic_id, "its text differs from the text that was sent for this Mem0 memory")
            continue
        claimed.add(atomic_id)
        checkpoint.record(
            mem0_id, user_id, MIGRATED, [atomic_id], str(record.get("content_sha256") or ""), resolved_by="operator"
        )
        confirmed += 1
        reporter.info(f"  {mem0_id}: confirmed by the operator as {atomic_id}, marked migrated")
    return confirmed


# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------


def print_summary(
    summary: Summary,
    *,
    dry_run: bool,
    export_path: str | None,
    export_complete: bool,
    checkpoint: Checkpoint | None,
    stream: TextIO,
) -> None:
    if dry_run:
        stream.write("\nDry run, nothing was written.\n")
        stream.write(
            f"{'user_id':<40} {'read':>8} {'empty':>8} {'migrated':>9} {'unresolved':>11} {'to migrate':>11}\n"
        )
        rows = list(summary.users.items())
        if summary.no_user is not None:
            rows.append((NO_USER_LABEL, summary.no_user))
        for user_id, stats in rows:
            to_migrate = (
                stats.read
                - stats.skipped_empty
                - stats.skipped_existing
                - stats.skipped_unresolved
                - stats.skipped_no_user
            )
            if stats.read_failed:
                note = "  (read failed)"
            elif stats.skipped_no_user:
                note = "  (skipped, see --assign-user-id)"
            elif user_id == NO_USER_LABEL and summary.assigned_user_id:
                note = f"  (as user {summary.assigned_user_id})"
            else:
                note = ""
            stream.write(
                f"{user_id:<40} {stats.read:>8} {stats.skipped_empty:>8} "
                f"{stats.skipped_existing:>9} {stats.skipped_unresolved:>11} {to_migrate:>11}{note}\n"
            )
    elif export_path:
        if export_complete:
            stream.write(f"\nExported {summary.total('read')} Mem0 memories to {export_path}\n")
        else:
            stream.write(
                f"\nExport incomplete: {export_path}{PARTIAL_SUFFIX} holds the {summary.total('read')} memories "
                f"read before the problem, and {export_path} was not created.\n"
            )
    skipped = (
        summary.total("skipped_existing")
        + summary.total("skipped_unresolved")
        + summary.total("skipped_empty")
        + summary.total("skipped_no_user")
    )
    # Count Atomic Memory user scopes: memories without a Mem0 user_id go to the --assign-user-id scope.
    user_scopes = set(summary.users)
    if summary.assigned_user_id and summary.no_user is not None and summary.no_user.read and not export_path:
        user_scopes.add(summary.assigned_user_id)
    pending, unknown = checkpoint.unresolved_counts() if checkpoint is not None else (0, 0)
    stream.write(
        f"\nSummary: users {len(user_scopes)}, read {summary.total('read')}, "
        f"migrated {summary.total('migrated')}, "
        f"skipped {skipped} (already migrated {summary.total('skipped_existing')}, "
        f"awaiting --resolve {summary.total('skipped_unresolved')}, "
        f"empty {summary.total('skipped_empty')}, no user_id {summary.total('skipped_no_user')}), "
        f"failed {summary.total('failed')}, users with read errors {summary.total('read_failed')}, "
        f"incomplete reads {summary.incomplete_reads}, "
        f"unresolved {pending + unknown} (pending {pending}, unknown {unknown})\n"
    )
    print_unresolved_note(checkpoint, stream)


def print_unresolved_note(checkpoint: Checkpoint | None, stream: TextIO) -> None:
    if checkpoint is None or not checkpoint.unresolved:
        return
    pending, unknown = checkpoint.unresolved_counts()
    stream.write(
        f"\n{pending + unknown} writes in {checkpoint.path} have an unconfirmed outcome (pending {pending}, "
        f"unknown {unknown}). They are not counted as migrated and are not sent again. Run with --resolve "
        "(same --api-url, --checkpoint and mode) to look them up in Atomic Memory. "
        "--retry-unresolved sends the ones still not found again, which can create duplicates.\n"
    )


def exit_code(summary: Summary, checkpoint: Checkpoint | None, *, export_incomplete: bool = False) -> int:
    if summary.failed or export_incomplete:
        return EXIT_FAILED
    if checkpoint is not None and checkpoint.unresolved:
        return EXIT_UNRESOLVED
    return EXIT_OK


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def make_mem0_client(api_key: str, host: str | None) -> Any:
    from mem0 import MemoryClient

    return MemoryClient(api_key=api_key, host=host)


def make_atomic_client(api_url: str, api_key: str) -> Any:
    from atomicmemory import MemoryClient

    client = MemoryClient(providers={"atomicmemory": {"api_url": api_url, "api_key": api_key}})
    client.initialize()
    return client


def close_client(client: Any | None) -> None:
    if client is not None and hasattr(client, "close"):
        client.close()


def run_resolve(
    args: argparse.Namespace,
    *,
    atomic_key: str,
    atomic_factory: Callable[[str, str], Any],
    whoami: Callable[[str, str], dict[str, Any] | None],
    reporter: Reporter,
    out: TextIO,
    sleep: Callable[[float], None],
) -> int:
    if not atomic_key:
        reporter.error("ATOMICMEMORY_API_KEY is not set (--resolve needs it)")
        return EXIT_SETUP
    mode = "reconcile" if args.reconcile else "verbatim"
    try:
        checkpoint = Checkpoint.read(args.checkpoint)
        if not checkpoint.exists:
            raise SetupError(f"no checkpoint at {args.checkpoint}; pass the --checkpoint of the migration to resolve")
        destination = destination_identity(
            args.api_url, atomic_key, whoami=whoami, max_retries=args.max_retries, reporter=reporter, sleep=sleep
        )
        checkpoint.verify(
            source=None,
            destination=destination,
            compare_project=True,
            mode=mode,
            all_users=False,
            assign_user_id=None,
        )
        # Lock, repair an interrupted tail and read again, then check the binding once more.
        checkpoint = Checkpoint.open_for_writing(args.checkpoint, reporter)
        try:
            checkpoint.verify(
                source=None,
                destination=destination,
                compare_project=True,
                mode=mode,
                all_users=False,
                assign_user_id=None,
            )
            atomic = atomic_factory(args.api_url, atomic_key)
        except BaseException:
            checkpoint.close()
            raise
    except SetupError as exc:
        reporter.error(str(exc))
        return EXIT_SETUP
    except OSError as exc:
        reporter.error(f"could not read checkpoint {args.checkpoint}: {describe_error(exc)}")
        return EXIT_SETUP
    except Exception as exc:
        reporter.error(f"could not set up the Atomic Memory client for {args.api_url}: {describe_error(exc)}")
        return EXIT_SETUP
    reporter.info("--resolve does not read Mem0, so the Mem0 account in the checkpoint was not checked")
    summary = Summary()
    before = len(checkpoint.unresolved)
    try:
        confirmed, _ = resolve_unresolved(
            checkpoint,
            atomic,
            reconcile=args.reconcile,
            summary=summary,
            max_retries=args.max_retries,
            reporter=reporter,
            sleep=sleep,
        )
        if args.confirm:
            confirmed += confirm_pairs(
                checkpoint,
                atomic,
                args.confirm,
                reconcile=args.reconcile,
                summary=summary,
                max_retries=args.max_retries,
                reporter=reporter,
                sleep=sleep,
            )
    except KeyboardInterrupt:
        reporter.error("interrupted; run --resolve again to continue")
        return EXIT_INTERRUPTED
    finally:
        checkpoint.close()
        close_client(atomic)
    pending, unknown = checkpoint.unresolved_counts()
    out.write(
        f"\nResolve: checked {before}, confirmed {confirmed}, lookup errors {summary.lookup_errors}, "
        f"refused --confirm {summary.confirm_errors}, "
        f"unresolved {pending + unknown} (pending {pending}, unknown {unknown})\n"
    )
    print_unresolved_note(checkpoint, out)
    return exit_code(summary, checkpoint)


def main(
    argv: list[str] | None = None,
    *,
    mem0_factory: Callable[[str, str | None], Any] = make_mem0_client,
    atomic_factory: Callable[[str, str], Any] = make_atomic_client,
    whoami: Callable[[str, str], dict[str, Any] | None] = fetch_whoami,
    installed_version: Callable[[str], str | None] = installed_package_version,
    environ: dict[str, str] | None = None,
    stdout: TextIO | None = None,
    stderr: TextIO | None = None,
    sleep: Callable[[float], None] = time.sleep,
) -> int:
    env = os.environ if environ is None else environ
    out = stdout if stdout is not None else sys.stdout
    parser = build_parser()
    args = parser.parse_args(argv)
    validate_args(parser, args)

    mem0_key_value = env.get("MEM0_API_KEY", "")
    atomic_key_value = env.get("ATOMICMEMORY_API_KEY", "")
    reporter = Reporter([mem0_key_value, atomic_key_value], quiet=args.quiet, stream=stderr)
    check_versions(reporter, installed_version)

    if args.resolve:
        return run_resolve(
            args,
            atomic_key=atomic_key_value,
            atomic_factory=atomic_factory,
            whoami=whoami,
            reporter=reporter,
            out=out,
            sleep=sleep,
        )

    writes = not (args.dry_run or args.export_only)
    mode = "reconcile" if args.reconcile else "verbatim"
    if not mem0_key_value:
        reporter.error("MEM0_API_KEY is not set")
        return EXIT_SETUP
    if writes and not atomic_key_value:
        reporter.error("ATOMICMEMORY_API_KEY is not set (not needed with --dry-run or --export-only)")
        return EXIT_SETUP
    if args.export_only:
        try:
            check_export_target(args.export_only)
        except SetupError as exc:
            reporter.error(str(exc))
            return EXIT_SETUP

    try:
        mem0 = mem0_factory(mem0_key_value, args.mem0_host)
    except Exception as exc:
        reporter.error(f"could not connect to Mem0: {describe_error(exc)}")
        return EXIT_SETUP

    # Check that the checkpoint belongs to this migration before any Mem0 read or any write.
    checkpoint: Checkpoint | None = None
    source: dict[str, Any] = {}
    destination: dict[str, Any] = {}
    new_assign_binding = False
    if not args.export_only:
        source = source_identity(mem0, args.mem0_host, reporter)
        try:
            # A writing run repairs an interrupted tail below, under its lock; a dry run only reports it.
            checkpoint = Checkpoint.read(args.checkpoint, None if writes else reporter)
            verify_project = writes or (checkpoint.exists and bool(atomic_key_value))
            if verify_project:
                destination = destination_identity(
                    args.api_url,
                    atomic_key_value,
                    whoami=whoami,
                    max_retries=args.max_retries,
                    reporter=reporter,
                    sleep=sleep,
                )
            else:
                destination = {"api_url": normalize_url(args.api_url)}
            if checkpoint.exists:
                new_assign_binding = checkpoint.verify(
                    source=source,
                    destination=destination,
                    compare_project=verify_project,
                    mode=mode,
                    all_users=args.all_users,
                    assign_user_id=args.assign_user_id,
                )
                if not verify_project:
                    reporter.warn(
                        "ATOMICMEMORY_API_KEY is not set, so this dry run checked the checkpoint against "
                        "everything except the Atomic Memory project, which was not verified"
                    )
        except SetupError as exc:
            reporter.error(str(exc))
            return EXIT_SETUP
        except OSError as exc:
            reporter.error(f"could not read checkpoint {args.checkpoint}: {describe_error(exc)}")
            return EXIT_SETUP

    # None means every memory the key can see (--all-users).
    user_ids = None if args.all_users else list(dict.fromkeys(args.user_ids))

    atomic = None
    if writes:
        assert checkpoint is not None
        try:
            atomic = atomic_factory(args.api_url, atomic_key_value)
        except Exception as exc:
            reporter.error(f"could not set up the Atomic Memory client for {args.api_url}: {describe_error(exc)}")
            return EXIT_SETUP
        try:
            # Lock for the whole run, repair an interrupted tail, and check the binding again on
            # what the file holds now (another run may have written it since the first read).
            checkpoint = Checkpoint.open_for_writing(args.checkpoint, reporter)
            if checkpoint.exists:
                new_assign_binding = checkpoint.verify(
                    source=source,
                    destination=destination,
                    compare_project=True,
                    mode=mode,
                    all_users=args.all_users,
                    assign_user_id=args.assign_user_id,
                )
                if new_assign_binding:
                    checkpoint.add_binding(args.assign_user_id)
            else:
                checkpoint.create(
                    source=source,
                    destination=destination,
                    mode=mode,
                    assign_user_id=args.assign_user_id if args.all_users else None,
                )
        except SetupError as exc:
            checkpoint.close()
            close_client(atomic)
            reporter.error(str(exc))
            return EXIT_SETUP
        except OSError as exc:
            checkpoint.close()
            close_client(atomic)
            reporter.error(f"could not write checkpoint {args.checkpoint}: {describe_error(exc)}")
            return EXIT_SETUP
        reporter.info(f"Writing to {args.api_url} in {mode} mode, checkpoint {args.checkpoint}")

    export_file: TextIO | None = None
    if args.export_only:
        try:
            export_file = open_private(args.export_only + PARTIAL_SUFFIX, exclusive=True, reporter=reporter)
        except OSError as exc:
            reporter.error(f"could not create {args.export_only}{PARTIAL_SUFFIX}: {describe_error(exc)}")
            return EXIT_SETUP

    interrupted = False
    summary = Summary()
    retry_keys: set[str] = set()
    try:
        if args.retry_unresolved and checkpoint is not None:
            _, retry_keys = resolve_unresolved(
                checkpoint,
                atomic,
                reconcile=args.reconcile,
                summary=summary,
                max_retries=args.max_retries,
                reporter=reporter,
                sleep=sleep,
                include_candidates=args.retry_with_candidates,
            )
        migrate(
            mem0=mem0,
            atomic=atomic,
            user_ids=user_ids,
            checkpoint=checkpoint,
            reconcile=args.reconcile,
            dry_run=args.dry_run,
            export_file=export_file,
            page_size=args.page_size,
            max_retries=args.max_retries,
            reporter=reporter,
            sleep=sleep,
            summary=summary,
            include_expired=args.include_expired,
            assign_user_id=args.assign_user_id,
            retry_keys=retry_keys,
        )
    except StopMigration as exc:
        reporter.error(
            f"the write of Mem0 memory {exc.key} for user {exc.user_id!r} had an unknown outcome "
            f"({describe_error(exc.cause)}): Atomic Memory may or may not have stored it. It is recorded as "
            "unknown in the checkpoint and the run stopped, so no further writes were sent. "
            "Run with --resolve before running the migration again"
        )
    except KeyboardInterrupt:
        interrupted = True
        reporter.error("interrupted; re-run the same command to continue from the checkpoint")
    finally:
        if export_file is not None:
            sync_close(export_file)
        if checkpoint is not None:
            checkpoint.close()
        close_client(atomic)

    export_complete = False
    if args.export_only:
        partial = args.export_only + PARTIAL_SUFFIX
        if not interrupted and not summary.failed:
            try:
                promote_export(partial, args.export_only)
                export_complete = True
            except OSError as exc:
                reporter.error(f"could not move {partial} to {args.export_only}: {describe_error(exc)}")
        if not export_complete:
            reporter.error(
                f"the export is incomplete. {partial} holds only the memories read before the problem and "
                f"{args.export_only} was not created. Remove {partial} (it holds memory text) and run the export again."
            )

    print_summary(
        summary,
        dry_run=args.dry_run,
        export_path=args.export_only,
        export_complete=export_complete,
        checkpoint=checkpoint,
        stream=out,
    )
    if interrupted:
        return EXIT_INTERRUPTED
    return exit_code(summary, checkpoint, export_incomplete=bool(args.export_only) and not export_complete)


if __name__ == "__main__":
    sys.exit(main())
