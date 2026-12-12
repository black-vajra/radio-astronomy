"""Selection of validated historical CHIME inventories."""

import hashlib
import json
import re

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from chime_metadata import (
    decode_inventory,
    validate_inventory,
)


VERSION = "0.2.0"


@dataclass(frozen=True)
class InventoryBaseline:
    report_path: Path
    payload_path: Path
    payload_sha256: str
    completed_utc: str
    inventory: dict


def select_inventories(root, before=None, limit=None):

    if limit is not None:
        if type(limit) is not int or limit < 1:
            raise ValueError("Invalid inventory limit")

    accepted = []

    root = Path(root).resolve()

    inventory_root = (
        root / "raw/chime-inventory"
    ).resolve()

    if before is None:
        before = datetime.now(timezone.utc)

    if before.tzinfo is None:
        raise ValueError(
            "Baseline cutoff must include timezone"
        )

    candidates = []
    rejected = []

    for path in (root / "reports").glob(
        "chime-monitor-*.json"
    ):

        try:

            report = decode_inventory(
                path.read_bytes()
            )

            if not isinstance(report, dict):
                raise ValueError("Invalid report structure")

            completed = datetime.fromisoformat(
                report["completed_utc"]
            )

            if completed.tzinfo is None:
                raise ValueError(
                    "Report timestamp lacks timezone"
                )

            if completed >= before:
                raise ValueError(
                    "Report outside historical cutoff"
                )

            candidates.append((
                completed, path, report
            ))

        except (
            OSError, ValueError,
            TypeError, KeyError
        ) as exc:

            rejected.append((
                path.name, str(exc)
            ))

    candidates.sort(
        key=lambda item: (item[0], item[1].name),
        reverse=True
    )

    for completed, path, report in candidates:

        try:

            if report.get("status") != "PASS":
                raise ValueError(
                    "Historical execution not successful"
                )

            if report.get("http_status") != 200:
                raise ValueError(
                    "Historical HTTP status not 200"
                )

            if report.get(
                "canonical_database_unchanged"
            ) is not True:
                raise ValueError(
                    "Database stability not established"
                )

            sha = report["payload_sha256"]

            if (
                not isinstance(sha, str)
                or not re.fullmatch(
                    r"[0-9a-f]{64}", sha
                )
            ):
                raise ValueError(
                    "Invalid payload fingerprint"
                )

            payload_path = (
                inventory_root / f"{sha}.json"
            )

            declared_path = (
                root / report["payload_path"]
            ).resolve()

            if (
                declared_path != payload_path
                or payload_path.is_symlink()
            ):
                raise ValueError(
                    "Unexpected payload path"
                )

            payload = payload_path.read_bytes()

            actual = hashlib.sha256(
                payload
            ).hexdigest()

            if actual != sha:
                raise ValueError(
                    "Payload checksum mismatch"
                )

            if report.get("payload_bytes") != len(payload):
                raise ValueError(
                    "Payload size mismatch"
                )

            inventory = decode_inventory(payload)

            if "inventory" not in report:
                raise ValueError(
                    "Embedded inventory missing"
                )

            if report["inventory"] != inventory:
                raise ValueError(
                    "Report differs from original inventory"
                )

            if not validate_inventory(
                inventory
            ).complete:
                raise ValueError(
                    "Historical metadata incomplete"
                )

            accepted.append(InventoryBaseline(
                report_path=path,
                payload_path=payload_path,
                payload_sha256=sha,
                completed_utc=completed.isoformat(),
                inventory=inventory,
            ))

            if limit is not None and len(accepted) >= limit:
                break

        except (
            OSError, ValueError,
            TypeError, KeyError
        ) as exc:

            rejected.append((
                path.name, str(exc)
            ))

    return tuple(accepted), tuple(rejected)


def select_baseline(root, before=None):
    inventories, rejected = select_inventories(
        root, before=before, limit=1
    )

    return (
        inventories[0] if inventories else None,
        rejected
    )
