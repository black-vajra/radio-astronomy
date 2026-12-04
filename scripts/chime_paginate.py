#!/usr/bin/env python3

import os
import fcntl
import sqlite3

import chime_acquire as adapter

STREAM = "catalog2-pagination-v1"
PAGE_SIZE = 5
MAX_PAGES_PER_RUN = 1

adapter.ADAPTER = "0.2.0-pagination"

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

def main():
    require(
        os.uname().nodename == "sable-hp",
        "Incorrect execution host"
    )

    require(
        adapter.CONFIG["acquisition"]["enabled"] is False,
        "Unexpected acquisition configuration"
    )

    require(
        adapter.DB.is_file(),
        "Canonical database missing"
    )

    with open(
        adapter.ROOT / "state/acquisition.lock", "a"
    ) as lock:

        fcntl.flock(
            lock,
            fcntl.LOCK_EX | fcntl.LOCK_NB
        )

        conn = sqlite3.connect(adapter.DB)

        try:
            run(conn)
        finally:
            conn.close()

def run(conn):
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA synchronous = FULL")
    conn.execute("PRAGMA busy_timeout = 5000")

    require(
        conn.execute(
            "PRAGMA user_version"
        ).fetchone() in ((1,), (2,)),
        "Unsupported schema version"
    )

    key = (
        adapter.SOURCE,
        adapter.CATALOG,
        adapter.VERSION,
        STREAM
    )

    print("RAD-P05-001 — RESUMABLE PAGINATION")
    print("Started:", adapter.utc())

    with conn:
        recovered = conn.execute("""
            UPDATE fetch_runs
            SET status = 'interrupted',
                completed_utc = ?,
                error_message = 'Recovered unfinished run'
            WHERE source_id = ?
              AND status = 'running'
        """, (
            adapter.utc(),
            adapter.SOURCE
        )).rowcount

    print("Recovered unfinished runs:", recovered)

    release = conn.execute("""
        SELECT expected_rows
        FROM catalog_releases
        WHERE source_id = ?
          AND catalog_id = ?
          AND version = ?
    """, key[:3]).fetchone()

    require(
        release is not None,
        "Catalog release metadata missing"
    )

    total = release[0]

    require(
        type(total) is int and total > 0,
        "Invalid expected catalog size"
    )

    total_pages = (
        total + PAGE_SIZE - 1
    ) // PAGE_SIZE

    with conn:
        conn.execute("""
            INSERT INTO checkpoints (
                source_id,
                catalog_id,
                catalog_version,
                stream_id,
                next_page,
                page_size,
                updated_utc,
                completed
            ) VALUES (?, ?, ?, ?, 1, ?, ?, 0)
            ON CONFLICT DO NOTHING
        """, (
            *key,
            PAGE_SIZE,
            adapter.utc()
        ))

    checkpoint = conn.execute("""
        SELECT next_page, page_size, completed
        FROM checkpoints
        WHERE source_id = ?
          AND catalog_id = ?
          AND catalog_version = ?
          AND stream_id = ?
    """, key).fetchone()

    page, stored_size, completed = checkpoint

    require(
        stored_size == PAGE_SIZE,
        "Checkpoint page-size mismatch"
    )

    print("Catalog rows:", total)
    print("Catalog pages:", total_pages)
    print("Next required page:", page)

    if completed:
        print("[PASS] Pagination already completed")
        return

    require(
        1 <= page <= total_pages,
        "Invalid checkpoint position"
    )

    for _ in range(MAX_PAGES_PER_RUN):

        print(f"\n=== PAGE {page} OF {total_pages} ===")

        sample, run_id, sha, retrieved = adapter.fetch(
            conn,
            f"/catalogs/{adapter.CATALOG}/bursts"
            f"?version={adapter.VERSION}"
            f"&page={page}&per_page={PAGE_SIZE}"
        )

        try:
            require(
                sample.get("catalog") == adapter.CATALOG,
                "Catalog mismatch"
            )

            require(
                sample.get("version") == adapter.VERSION,
                "Version mismatch"
            )

            require(
                sample.get("page") == page,
                "Page mismatch"
            )

            require(
                sample.get("per_page") == PAGE_SIZE,
                "Page-size mismatch"
            )

            require(
                sample.get("total") == total,
                "Catalog total changed"
            )

            require(
                sample.get("pages") == total_pages,
                "Page-count mismatch"
            )

            rows = sample["rows"]

            expected = min(
                PAGE_SIZE,
                total - (page - 1) * PAGE_SIZE
            )

            require(
                isinstance(rows, list)
                and len(rows) == expected,
                "Unexpected page row count"
            )

            require(
                all(isinstance(r, dict) for r in rows),
                "Invalid row structure"
            )

            identities = []

            for row in rows:
                event = row.get("event_id")
                sub = row.get("sub_num")

                require(
                    isinstance(event, str)
                    and bool(event.strip()),
                    "Invalid event identifier"
                )

                require(
                    type(sub) is int and sub >= 0,
                    "Invalid sub-burst identifier"
                )

                identities.append((event, sub))

            require(
                len(set(identities)) == len(rows),
                "Duplicate identity within page"
            )

            final_page = page == total_pages

            # All scientific records and the cursor
            # advance within one SQLite transaction.

            with conn:
                inserted, reused = adapter.ingest(
                    conn,
                    rows,
                    run_id,
                    sha,
                    retrieved
                )

                updated = conn.execute("""
                    UPDATE checkpoints
                    SET next_page = ?,
                        updated_utc = ?,
                        completed = ?
                    WHERE source_id = ?
                      AND catalog_id = ?
                      AND catalog_version = ?
                      AND stream_id = ?
                      AND next_page = ?
                """, (
                    page + 1,
                    adapter.utc(),
                    int(final_page),
                    *key,
                    page
                )).rowcount

                require(
                    updated == 1,
                    "Checkpoint update failed"
                )

                adapter.finish(conn, run_id)

        except BaseException as exc:
            adapter.fail_run(conn, run_id, exc)
            raise

        print("[PASS] Page transaction committed")
        print("Rows received:", len(rows))
        print("New observations:", inserted)
        print("Existing observations:", reused)
        print("Next checkpoint:", page + 1)

        if final_page:
            print("Pagination completed")
            break

        page += 1

    require(
        conn.execute(
            "PRAGMA integrity_check"
        ).fetchone() == ("ok",),
        "Database integrity failure"
    )

    require(
        conn.execute(
            "PRAGMA foreign_key_check"
        ).fetchall() == [],
        "Foreign key integrity failure"
    )

    print("\n=== CHECKPOINT INVENTORY ===")

    for row in conn.execute("""
        SELECT catalog_id,
               catalog_version,
               next_page,
               page_size,
               completed
        FROM checkpoints
    """):
        print(row)

    print("\n=== ARCHIVE COUNTS ===")

    for table in (
        "fetch_runs",
        "raw_payloads",
        "source_records",
        "observations",
        "observation_links",
        "checkpoints"
    ):
        count = conn.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()[0]

        print(f"{table:24s} {count:8d}")

    print("[PASS] Database integrity")
    print("[PASS] Foreign key integrity")
    print("[PASS] RAD-P05-001")
    print("Completed:", adapter.utc())

if __name__ == "__main__":
    main()
