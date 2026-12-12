import io
import unittest

from contextlib import redirect_stdout
from unittest.mock import patch

import test_chime_monitor as integration

monitor = integration.monitor


class SafeguardTests(unittest.TestCase):

    def setUp(self):
        self.h = integration.MonitorTests()
        self.addCleanup(self.h.doCleanups)
        self.h.setUp()

        for name, value in (
            ("ROOT", self.h.root),
            ("DB", self.h.db)
        ):
            p = patch.object(monitor, name, value)
            p.start()
            self.addCleanup(p.stop)

    def test_storage_rejection(self):
        output = io.StringIO()

        with (
            patch.object(
                monitor.adapter, "storage_check",
                side_effect=RuntimeError("Storage ceiling")
            ),
            patch.object(monitor, "urlopen") as network,
            redirect_stdout(output)
        ):
            with self.assertRaises(SystemExit) as exc:
                monitor.main()

        self.assertEqual(exc.exception.code, 1)
        network.assert_not_called()
        self.assertIn("Storage prerequisite", output.getvalue())
        self.assertEqual(list(self.h.reports.iterdir()), [])

    def test_database_unavailable(self):
        output = io.StringIO()

        with (
            patch.object(monitor.adapter, "storage_check"),
            patch.object(monitor, "DB", self.h.root / "missing.db"),
            patch.object(monitor, "urlopen") as network,
            redirect_stdout(output)
        ):
            with self.assertRaises(SystemExit) as exc:
                monitor.main()

        self.assertEqual(exc.exception.code, 1)
        network.assert_not_called()
        self.assertIn("Database prerequisite", output.getvalue())
        self.assertEqual(list(self.h.reports.iterdir()), [])

    def test_final_database_read_failure(self):
        import json
        from pathlib import Path

        original_read = Path.read_bytes
        reads = 0

        def controlled_read(path):
            nonlocal reads

            if path == self.h.db:
                reads += 1

                if reads == 2:
                    raise OSError("Simulated final read failure")

            return original_read(path)

        with (
            patch.object(monitor.adapter, "storage_check"),
            patch.object(
                monitor, "urlopen",
                return_value=integration.MockResponse(
                    self.h.complete
                )
            ),
            patch.object(Path, "read_bytes", controlled_read),
            redirect_stdout(io.StringIO())
        ):
            with self.assertRaises(SystemExit) as exc:
                monitor.main()

        self.assertEqual(exc.exception.code, 1)

        path = next(self.h.reports.glob("chime-monitor-*.json"))
        report = json.loads(path.read_text())

        self.assertEqual(report["status"], "FAIL")
        self.assertEqual(report["metadata_status"], "COMPLETE")
        self.assertIsNone(report["canonical_database_unchanged"])
        self.assertIn("database_verification_error", report)

        self.assertEqual(
            (self.h.root / report["payload_path"]).read_bytes(),
            self.h.complete
        )

        self.assertEqual(
            self.h.db.read_bytes(), self.h.original_db
        )

    def test_redirect_rejection(self):
        from urllib.request import Request
        from urllib.error import HTTPError

        handler = monitor.RejectRedirect()

        with self.assertRaises(HTTPError) as exc:
            handler.redirect_request(
                Request(monitor.URL),
                None,
                302,
                "Found",
                {"Location": "https://example.invalid/"},
                "https://example.invalid/"
            )

        self.assertEqual(exc.exception.code, 302)
        self.assertIn("redirect rejected", str(exc.exception))

    def test_http_error_without_headers(self):
        from urllib.error import HTTPError

        error = HTTPError(
            monitor.URL, 503,
            "Service unavailable", None, None
        )

        code, report = self.h.execute(exception=error)

        self.assertEqual(code, 1)
        self.assertEqual(report["status"], "FAIL")
        self.assertEqual(report["http_status"], 503)
        self.assertIsNone(report["retry_after"])
        self.assertEqual(report["transport_status"], "FAIL")

    def test_acquisition_lock_contention(self):
        import fcntl

        path = self.h.root / "state/acquisition.lock"
        output = io.StringIO()

        with path.open("a") as held:
            fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)

            with (
                patch.object(monitor, "main") as execution,
                redirect_stdout(output)
            ):
                with self.assertRaises(SystemExit) as exc:
                    monitor.run_locked()

            self.assertEqual(exc.exception.code, 1)
            execution.assert_not_called()

        self.assertIn("Acquisition lock occupied",
                      output.getvalue())

    def test_acquisition_lock_available(self):
        with patch.object(monitor, "main") as execution:
            monitor.run_locked()

        execution.assert_called_once_with()

    def test_acquisition_lock_unavailable(self):
        output = io.StringIO()

        with (
            patch.object(monitor, "ROOT",
                         self.h.root / "missing"),
            patch.object(monitor, "main") as execution,
            redirect_stdout(output)
        ):
            with self.assertRaises(SystemExit) as exc:
                monitor.run_locked()

        self.assertEqual(exc.exception.code, 1)
        execution.assert_not_called()
        self.assertIn("Acquisition lock access",
                      output.getvalue())

    def test_exclusive_evidence_creation(self):
        path = self.h.raw / "durability-test.json"

        monitor.save(path, b"original evidence", 0o400)

        self.assertEqual(path.read_bytes(), b"original evidence")
        self.assertEqual(path.stat().st_mode & 0o777, 0o400)

        with self.assertRaises(FileExistsError):
            monitor.save(path, b"replacement evidence")

        self.assertEqual(path.read_bytes(), b"original evidence")
        self.assertEqual(list(self.h.raw.glob(".monitor-*")), [])

    def test_inventory_symlink_rejection(self):
        import hashlib

        target = self.h.root / "external-payload.json"
        target.write_bytes(self.h.complete)

        sha = hashlib.sha256(self.h.complete).hexdigest()
        path = self.h.raw / f"{sha}.json"
        path.symlink_to(target)

        code, report = self.h.execute(self.h.complete)

        self.assertEqual(code, 1)
        self.assertEqual(report["status"], "FAIL")
        self.assertIn("symlink", report["error"])
        self.assertTrue(path.is_symlink())
        self.assertEqual(target.read_bytes(), self.h.complete)

    def test_directory_synchronization(self):
        path = self.h.raw / "sync-test.json"

        with patch.object(
            monitor.os, "fsync", wraps=monitor.os.fsync
        ) as sync:
            monitor.save(path, b"verified evidence")

        self.assertEqual(sync.call_count, 2)
        self.assertEqual(path.read_bytes(), b"verified evidence")
