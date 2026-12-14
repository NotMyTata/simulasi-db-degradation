import logging
import signal
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

import httpx
import psycopg
from psycopg.rows import dict_row

from collector.config import normalize_psycopg_dsn, settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("neon-collector")


@dataclass
class PreviousCounters:
    timestamp_monotonic: float
    xact_commit: int
    xact_rollback: int
    deadlocks: int
    pgss_calls: int | None = None
    pgss_total_exec_time_ms: float | None = None


class NeonMetricsCollector:
    """Read-only PostgreSQL metrics collector targeting Neon PostgreSQL."""

    def __init__(self) -> None:
        self._prev: PreviousCounters | None = None
        self._max_connections_cache: int | None = None
        self._pgss_checked: bool = False
        self._pgss_available: bool = True

    def _is_configured_dsn(self, dsn: str) -> bool:
        if not dsn or not dsn.strip():
            return False
        placeholders = ("USER:PASSWORD@HOST", "your_neon_connection_string", "example.com")
        return not any(token in dsn for token in placeholders)

    def _safe_set_timeouts(self, cur: psycopg.Cursor[Any]) -> None:
        """Apply read-only and statement timeout safely without breaking poolers."""
        try:
            cur.execute(
                f"SET statement_timeout = {int(settings.db_statement_timeout_ms)}"
            )
        except psycopg.Error as exc:
            logger.debug("Could not set statement_timeout (pooler restriction?): %s", exc)

    def _fetch_pg_stat_statements(
        self, cur: psycopg.Cursor[Any]
    ) -> tuple[bool, dict[str, Any] | None]:
        """Query pg_stat_statements if installed and accessible; return (available, stats)."""
        try:
            cur.execute(
                """
                SELECT EXISTS (
                    SELECT 1 FROM pg_extension WHERE extname = 'pg_stat_statements'
                ) AS installed
                """
            )
            ext_row = cur.fetchone()
            if not ext_row or not ext_row.get("installed"):
                if not self._pgss_checked:
                    logger.info(
                        "pg_stat_statements extension is not installed; "
                        "falling back to pg_stat_activity + probe latency."
                    )
                self._pgss_checked = True
                self._pgss_available = False
                return False, None

            cur.execute(
                """
                SELECT
                    COALESCE(SUM(calls), 0)::bigint AS total_calls,
                    COALESCE(SUM(total_exec_time), 0.0)::double precision AS total_exec_time_ms,
                    COALESCE(MAX(max_exec_time), 0.0)::double precision AS max_exec_time_ms,
                    CASE
                        WHEN COALESCE(SUM(calls), 0) > 0
                        THEN (SUM(total_exec_time) / SUM(calls))::double precision
                        ELSE 0.0
                    END AS cumulative_mean_exec_time_ms
                FROM pg_stat_statements
                WHERE dbid = (SELECT oid FROM pg_database WHERE datname = current_database())
                  AND query NOT ILIKE '%pg_stat_%'
                  AND query NOT ILIKE '%pg_locks%'
                """
            )
            row = cur.fetchone()
            self._pgss_checked = True
            self._pgss_available = True
            return True, dict(row) if row else None
        except psycopg.Error as exc:
            if not self._pgss_checked or self._pgss_available:
                logger.warning(
                    "pg_stat_statements unavailable (%s); using graceful fallback.",
                    exc.__class__.__name__,
                )
            self._pgss_checked = True
            self._pgss_available = False
            return False, None

    def collect_once(self) -> dict[str, Any]:
        """Collect all 10 required PostgreSQL metrics in UTC."""
        collected_at = datetime.now(timezone.utc).isoformat()
        now_mono = time.monotonic()
        raw_dsn = settings.database_url
        dsn = normalize_psycopg_dsn(raw_dsn)

        base_payload: dict[str, Any] = {
            "collected_at_utc": collected_at,
            "database_name": None,
            "database_availability": False,
            "probe_latency_ms": None,
            "active_connections": 0,
            "total_connections": 0,
            "idle_connections": 0,
            "idle_in_transaction_connections": 0,
            "max_connections": self._max_connections_cache or 100,
            "transaction_commits": 0,
            "transaction_rollbacks": 0,
            "commits_per_sec": 0.0,
            "rollbacks_per_sec": 0.0,
            "rollback_ratio_pct": 0.0,
            "query_exec_time_ms": 0.0,
            "max_query_exec_time_ms": 0.0,
            "cache_hit_ratio": 0.0,
            "deadlocks": 0,
            "deadlocks_delta": 0,
            "lock_waits": 0,
            "long_running_queries": 0,
            "max_query_duration_seconds": 0.0,
            "database_size_bytes": 0,
            "database_size_mb": 0.0,
            "pg_stat_statements_available": False,
            "collection_error": None,
        }

        if not self._is_configured_dsn(dsn):
            msg = "DATABASE_URL is missing or still uses a placeholder value."
            logger.warning(msg)
            base_payload["collection_error"] = msg
            return base_payload

        try:
            probe_start = time.monotonic()
            with psycopg.connect(
                dsn,
                connect_timeout=settings.db_connect_timeout_seconds,
                autocommit=True,
                application_name="neon-db-monitor-collector",
                row_factory=dict_row,
            ) as conn:
                with conn.cursor() as cur:
                    self._safe_set_timeouts(cur)

                    # 1. Availability & lightweight probe latency
                    cur.execute("SELECT 1 AS ok, current_database() AS db_name")
                    probe_row = cur.fetchone()
                    probe_latency_ms = round((time.monotonic() - probe_start) * 1000.0, 3)

                    base_payload["database_availability"] = True
                    base_payload["probe_latency_ms"] = probe_latency_ms
                    base_payload["database_name"] = (
                        probe_row["db_name"] if probe_row else None
                    )

                    # Max connections (cached after first lookup to reduce overhead)
                    if self._max_connections_cache is None:
                        try:
                            cur.execute(
                                "SELECT setting::int AS max_conn FROM pg_settings WHERE name = 'max_connections'"
                            )
                            max_row = cur.fetchone()
                            if max_row and max_row.get("max_conn"):
                                self._max_connections_cache = int(max_row["max_conn"])
                        except psycopg.Error as exc:
                            logger.debug("Could not read max_connections: %s", exc)
                    base_payload["max_connections"] = self._max_connections_cache or 100

                    # 2. pg_stat_activity: active connections, lock-wait sessions, long-running queries
                    cur.execute(
                        """
                        SELECT
                            COUNT(*) FILTER (
                                WHERE state = 'active' AND pid <> pg_backend_pid()
                            )::int AS active_connections,
                            COUNT(*) FILTER (
                                WHERE pid <> pg_backend_pid()
                            )::int AS total_connections,
                            COUNT(*) FILTER (
                                WHERE state = 'idle' AND pid <> pg_backend_pid()
                            )::int AS idle_connections,
                            COUNT(*) FILTER (
                                WHERE state IN ('idle in transaction', 'idle in transaction (aborted)')
                                  AND pid <> pg_backend_pid()
                            )::int AS idle_in_transaction_connections,
                            COUNT(*) FILTER (
                                WHERE wait_event_type = 'Lock' AND pid <> pg_backend_pid()
                            )::int AS lock_wait_sessions,
                            COUNT(*) FILTER (
                                WHERE state = 'active'
                                  AND pid <> pg_backend_pid()
                                  AND query_start IS NOT NULL
                                  AND EXTRACT(EPOCH FROM (NOW() - query_start)) >= %(threshold)s
                            )::int AS long_running_queries,
                            COALESCE(
                                AVG(EXTRACT(EPOCH FROM (NOW() - query_start)) * 1000.0) FILTER (
                                    WHERE state = 'active'
                                      AND pid <> pg_backend_pid()
                                      AND query_start IS NOT NULL
                                ),
                                0.0
                            )::double precision AS active_avg_ms,
                            COALESCE(
                                MAX(EXTRACT(EPOCH FROM (NOW() - query_start))) FILTER (
                                    WHERE state = 'active'
                                      AND pid <> pg_backend_pid()
                                      AND query_start IS NOT NULL
                                ),
                                0.0
                            )::double precision AS max_query_duration_seconds
                        FROM pg_stat_activity
                        WHERE datname = current_database()
                        """,
                        {"threshold": settings.long_running_query_threshold_seconds},
                    )
                    act_row = cur.fetchone() or {}
                    base_payload["active_connections"] = int(act_row.get("active_connections", 0))
                    base_payload["total_connections"] = int(act_row.get("total_connections", 0))
                    base_payload["idle_connections"] = int(act_row.get("idle_connections", 0))
                    base_payload["idle_in_transaction_connections"] = int(
                        act_row.get("idle_in_transaction_connections", 0)
                    )
                    base_payload["long_running_queries"] = int(
                        act_row.get("long_running_queries", 0)
                    )
                    base_payload["max_query_duration_seconds"] = round(
                        float(act_row.get("max_query_duration_seconds", 0.0)), 3
                    )

                    # 3. pg_locks: ungranted lock waits
                    ungranted_locks = 0
                    try:
                        cur.execute(
                            """
                            SELECT COUNT(*)::int AS ungranted_locks
                            FROM pg_locks l
                            LEFT JOIN pg_database d ON l.database = d.oid
                            WHERE NOT l.granted
                              AND (d.datname = current_database() OR l.database IS NULL OR l.database = 0)
                            """
                        )
                        lock_row = cur.fetchone() or {}
                        ungranted_locks = int(lock_row.get("ungranted_locks", 0))
                    except psycopg.Error as exc:
                        logger.warning("pg_locks query failed gracefully: %s", exc)

                    lock_wait_sessions = int(act_row.get("lock_wait_sessions", 0))
                    base_payload["lock_waits"] = max(ungranted_locks, lock_wait_sessions)

                    # 4. pg_stat_database + pg_database_size: commits, rollbacks, cache hit, deadlocks, size
                    cur.execute(
                        """
                        SELECT
                            COALESCE(xact_commit, 0)::bigint AS xact_commit,
                            COALESCE(xact_rollback, 0)::bigint AS xact_rollback,
                            COALESCE(blks_hit, 0)::bigint AS blks_hit,
                            COALESCE(blks_read, 0)::bigint AS blks_read,
                            COALESCE(deadlocks, 0)::bigint AS deadlocks,
                            CASE
                                WHEN (COALESCE(blks_hit, 0) + COALESCE(blks_read, 0)) > 0
                                THEN ROUND(
                                    (blks_hit::numeric * 100.0) / (blks_hit + blks_read),
                                    4
                                )::double precision
                                ELSE 100.0
                            END AS cache_hit_ratio,
                            pg_database_size(current_database())::bigint AS db_size_bytes
                        FROM pg_stat_database
                        WHERE datname = current_database()
                        """
                    )
                    db_row = cur.fetchone() or {}
                    commits = int(db_row.get("xact_commit", 0))
                    rollbacks = int(db_row.get("xact_rollback", 0))
                    deadlocks = int(db_row.get("deadlocks", 0))
                    db_size_bytes = int(db_row.get("db_size_bytes", 0))

                    base_payload["transaction_commits"] = commits
                    base_payload["transaction_rollbacks"] = rollbacks
                    base_payload["deadlocks"] = deadlocks
                    base_payload["cache_hit_ratio"] = round(
                        float(db_row.get("cache_hit_ratio", 100.0)), 4
                    )
                    base_payload["database_size_bytes"] = db_size_bytes
                    base_payload["database_size_mb"] = round(
                        db_size_bytes / (1024.0 * 1024.0), 3
                    )

                    # Compute interval rates against previous snapshot
                    commits_per_sec = 0.0
                    rollbacks_per_sec = 0.0
                    rollback_ratio_pct = 0.0
                    deadlocks_delta = 0

                    if self._prev is not None:
                        elapsed = max(now_mono - self._prev.timestamp_monotonic, 0.1)
                        delta_commits = max(0, commits - self._prev.xact_commit)
                        delta_rollbacks = max(0, rollbacks - self._prev.xact_rollback)
                        deadlocks_delta = max(0, deadlocks - self._prev.deadlocks)

                        commits_per_sec = round(delta_commits / elapsed, 3)
                        rollbacks_per_sec = round(delta_rollbacks / elapsed, 3)
                        total_xact_delta = delta_commits + delta_rollbacks
                        if total_xact_delta > 0:
                            rollback_ratio_pct = round(
                                (delta_rollbacks / total_xact_delta) * 100.0, 3
                            )

                    base_payload["commits_per_sec"] = commits_per_sec
                    base_payload["rollbacks_per_sec"] = rollbacks_per_sec
                    base_payload["rollback_ratio_pct"] = rollback_ratio_pct
                    base_payload["deadlocks_delta"] = deadlocks_delta

                    # 5. Query execution time (pg_stat_statements if available, else graceful fallback)
                    pgss_ok, pgss_row = self._fetch_pg_stat_statements(cur)
                    base_payload["pg_stat_statements_available"] = pgss_ok

                    pgss_calls: int | None = None
                    pgss_total_exec_ms: float | None = None

                    if pgss_ok and pgss_row is not None:
                        pgss_calls = int(pgss_row.get("total_calls", 0))
                        pgss_total_exec_ms = float(pgss_row.get("total_exec_time_ms", 0.0))
                        cum_mean_ms = float(pgss_row.get("cumulative_mean_exec_time_ms", 0.0))
                        max_exec_ms = float(pgss_row.get("max_exec_time_ms", 0.0))

                        interval_mean_ms = cum_mean_ms
                        if (
                            self._prev is not None
                            and self._prev.pgss_calls is not None
                            and self._prev.pgss_total_exec_time_ms is not None
                            and pgss_calls > self._prev.pgss_calls
                            and pgss_total_exec_ms >= self._prev.pgss_total_exec_time_ms
                        ):
                            delta_calls = pgss_calls - self._prev.pgss_calls
                            delta_time = pgss_total_exec_ms - self._prev.pgss_total_exec_time_ms
                            interval_mean_ms = delta_time / delta_calls

                        base_payload["query_exec_time_ms"] = round(interval_mean_ms, 3)
                        base_payload["max_query_exec_time_ms"] = round(max_exec_ms, 3)
                    else:
                        # Fallback: active query average duration from pg_stat_activity, or probe latency
                        active_avg_ms = float(act_row.get("active_avg_ms", 0.0))
                        max_active_ms = base_payload["max_query_duration_seconds"] * 1000.0
                        fallback_exec_ms = (
                            active_avg_ms if active_avg_ms > 0.0 else probe_latency_ms
                        )
                        base_payload["query_exec_time_ms"] = round(fallback_exec_ms, 3)
                        base_payload["max_query_exec_time_ms"] = round(
                            max(max_active_ms, probe_latency_ms), 3
                        )

                    self._prev = PreviousCounters(
                        timestamp_monotonic=now_mono,
                        xact_commit=commits,
                        xact_rollback=rollbacks,
                        deadlocks=deadlocks,
                        pgss_calls=pgss_calls,
                        pgss_total_exec_time_ms=pgss_total_exec_ms,
                    )

        except psycopg.Error as exc:
            err_msg = f"PostgreSQL connection/query error: {exc}"
            logger.error(err_msg)
            base_payload["database_availability"] = False
            base_payload["collection_error"] = err_msg
        except Exception as exc:
            err_msg = f"Unexpected collector error: {exc}"
            logger.exception(err_msg)
            base_payload["database_availability"] = False
            base_payload["collection_error"] = err_msg

        return base_payload


def post_snapshot(client: httpx.Client, payload: dict[str, Any]) -> None:
    """Send collected snapshot to monitoring backend with short retry."""
    for attempt in range(1, 4):
        try:
            resp = client.post(
                settings.backend_ingest_url,
                json=payload,
                timeout=settings.backend_timeout_seconds,
            )
            if resp.status_code < 300:
                data = resp.json()
                logger.info(
                    "Snapshot stored | avail=%s | status=%s | active_conn=%s | exec_ms=%.2f | lock_waits=%s",
                    payload["database_availability"],
                    data.get("health_status", "UNKNOWN"),
                    payload["active_connections"],
                    payload["query_exec_time_ms"],
                    payload["lock_waits"],
                )
                return
            logger.warning(
                "Backend returned HTTP %s on attempt %d: %s",
                resp.status_code,
                attempt,
                resp.text[:300],
            )
        except httpx.HTTPError as exc:
            logger.warning(
                "Failed to deliver snapshot to backend (attempt %d/3): %s",
                attempt,
                exc,
            )
        time.sleep(min(2 * attempt, 5))


def run_loop() -> None:
    interval = max(5.0, float(settings.collection_interval_seconds))
    collector = NeonMetricsCollector()
    running = True

    def _handle_signal(signum: int, _frame: Any) -> None:
        nonlocal running
        logger.info("Received signal %s; shutting down collector cleanly.", signum)
        running = False

    signal.signal(signal.SIGINT, _handle_signal)
    signal.signal(signal.SIGTERM, _handle_signal)

    logger.info(
        "Starting Neon PostgreSQL metrics collector (interval=%.1fs, target=%s)",
        interval,
        settings.backend_ingest_url,
    )

    with httpx.Client() as client:
        while running:
            cycle_start = time.monotonic()
            snapshot = collector.collect_once()
            post_snapshot(client, snapshot)

            elapsed = time.monotonic() - cycle_start
            sleep_for = max(1.0, interval - elapsed)
            end_sleep = time.monotonic() + sleep_for
            while running and time.monotonic() < end_sleep:
                time.sleep(min(0.5, max(0.0, end_sleep - time.monotonic())))
