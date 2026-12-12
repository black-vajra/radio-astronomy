"""Offline validation of CHIME/FRB catalogue inventory metadata."""

from dataclasses import dataclass
from datetime import date
from urllib.parse import urlsplit


VERSION = "0.1.0"

EXPECTED_PUBLISHED = frozenset({
    "catalog2",
    "catalog1",
    "outriggers1",
    "basecat1",
    "repeaters",
})

COUNT_FIELDS = (
    "rows",
    "bursts",
    "repeat_rows",
    "repeating_sources",
)


@dataclass(frozen=True)
class ValidationResult:
    status: str
    errors: tuple[str, ...]
    warnings: tuple[str, ...]
    catalog_ids: tuple[str, ...]
    published_ids: tuple[str, ...]

    @property
    def complete(self):
        return self.status == "COMPLETE"


def nonempty_string(value):
    return isinstance(value, str) and bool(value.strip())


def valid_count(value):
    return type(value) is int and value >= 0


def valid_date(value):

    if value is None:
        return True

    if not isinstance(value, str):
        return False

    try:
        parsed = date.fromisoformat(value)
        return parsed.isoformat() == value
    except ValueError:
        return False


def valid_api_link(value, catalog_id, suffix=""):

    if not nonempty_string(value):
        return False

    try:
        parsed = urlsplit(value)
    except ValueError:
        return False

    return (
        parsed.scheme == "https"
        and parsed.netloc == "chime-frb.ca"
        and parsed.path ==
            f"/api/v1/catalogs/{catalog_id}{suffix}"
        and not parsed.query
        and not parsed.fragment
    )


def validate_inventory(data, expected=EXPECTED_PUBLISHED):

    errors = []
    warnings = []
    seen = set()
    published_ids = set()

    def result():

        status = (
            "INVALID" if errors else
            "DEGRADED" if warnings else
            "COMPLETE"
        )

        return ValidationResult(
            status=status,
            errors=tuple(errors),
            warnings=tuple(warnings),
            catalog_ids=tuple(sorted(seen)),
            published_ids=tuple(sorted(published_ids)),
        )

    if not isinstance(data, dict):
        errors.append("Inventory root must be an object")
        return result()

    catalogs = data.get("catalogs")

    if not isinstance(catalogs, list):
        errors.append("catalogs must be an array")
        return result()

    for index, entry in enumerate(catalogs):

        if not isinstance(entry, dict):
            errors.append(
                f"Entry {index}: expected object"
            )
            continue

        cid = entry.get("id")

        if not nonempty_string(cid):
            errors.append(
                f"Entry {index}: invalid catalogue ID"
            )
            continue

        if cid in seen:
            errors.append(f"{cid}: duplicate catalogue ID")
            continue

        seen.add(cid)

        required = (
            "published",
            "latest_version",
            "versions",
            "counts",
            "links",
        )

        missing = [
            field for field in required
            if field not in entry
        ]

        if missing:
            errors.append(
                f"{cid}: missing fields {missing}"
            )
            continue

        published = entry["published"]
        latest = entry["latest_version"]
        versions = entry["versions"]
        counts = entry["counts"]
        links = entry["links"]

        if type(published) is not bool:
            errors.append(
                f"{cid}: published must be boolean"
            )
            continue

        if not isinstance(versions, list):
            errors.append(
                f"{cid}: versions must be an array"
            )
            continue

        if not isinstance(links, dict):
            errors.append(
                f"{cid}: links must be an object"
            )
            continue

        if not published:

            if (
                latest is not None
                or versions
                or counts is not None
            ):
                errors.append(
                    f"{cid}: inconsistent unpublished metadata"
                )

            if cid in expected:
                warnings.append(
                    f"{cid}: expected published catalogue "
                    "reported unpublished"
                )

            continue

        published_ids.add(cid)

        if not nonempty_string(latest):
            warnings.append(
                f"{cid}: latest version unavailable"
            )

        if not versions:
            warnings.append(
                f"{cid}: version inventory empty"
            )

        version_ids = set()

        for version in versions:

            if not isinstance(version, dict):
                errors.append(
                    f"{cid}: invalid version entry"
                )
                continue

            vid = version.get("version")

            if not nonempty_string(vid):
                errors.append(
                    f"{cid}: invalid version identifier"
                )
                continue

            if vid in version_ids:
                errors.append(
                    f"{cid}: duplicate version {vid}"
                )

            version_ids.add(vid)

            if not valid_date(
                version.get("published_at")
            ):
                errors.append(
                    f"{cid}: invalid publication date"
                )

        if (
            nonempty_string(latest)
            and versions
            and latest not in version_ids
        ):
            errors.append(
                f"{cid}: latest version absent "
                "from version inventory"
            )

        if counts is None:
            warnings.append(
                f"{cid}: record counts unavailable"
            )

        elif not isinstance(counts, dict):
            errors.append(
                f"{cid}: counts must be an object"
            )

        else:

            for field in COUNT_FIELDS:

                if field not in counts:
                    warnings.append(
                        f"{cid}: count {field} unavailable"
                    )

                elif not valid_count(counts[field]):
                    errors.append(
                        f"{cid}: invalid count {field}"
                    )

        for key, suffix in (
            ("self", ""),
            ("bursts", "/bursts"),
        ):

            if key not in links or links[key] is None:
                warnings.append(
                    f"{cid}: API link {key} unavailable"
                )

            elif not valid_api_link(
                links[key], cid, suffix
            ):
                errors.append(
                    f"{cid}: invalid API link {key}"
                )

    for cid in sorted(expected - seen):
        warnings.append(
            f"{cid}: expected catalogue absent"
        )

    return result()


def decode_inventory(payload):
    """Decode JSON without ambiguous or nonfinite values."""

    import json
    import math

    def reject_constant(value):
        raise ValueError(
            f"Nonstandard JSON constant: {value}"
        )

    def finite_float(value):
        number = float(value)

        if not math.isfinite(number):
            raise ValueError(
                f"Nonfinite JSON number: {value}"
            )

        return number

    def unique_object(pairs):
        result = {}

        for key, value in pairs:

            if key in result:
                raise ValueError(
                    f"Duplicate JSON key: {key}"
                )

            result[key] = value

        return result

    return json.loads(
        payload,
        parse_constant=reject_constant,
        parse_float=finite_float,
        object_pairs_hook=unique_object,
    )


@dataclass(frozen=True)
class RevisionResult:
    status: str
    added: tuple[str, ...] = ()
    removed: tuple[str, ...] = ()
    changed: tuple[str, ...] = ()
    details: tuple[str, ...] = ()


def inventory_signature(data):
    """Normalize validated scientific inventory metadata."""

    validation = validate_inventory(data)

    if not validation.complete:
        raise ValueError(
            "Cannot normalize incomplete inventory"
        )

    normalized = {}

    for entry in data["catalogs"]:

        cid = entry["id"]

        normalized[cid] = {
            "published": entry["published"],
            "latest_version": entry["latest_version"],
            "versions": tuple(sorted(
                (
                    version["version"],
                    version.get("published_at")
                )
                for version in entry["versions"]
            )),
            "counts": (
                dict(entry["counts"])
                if entry["counts"] is not None
                else None
            ),
            "doi": entry.get("doi"),
            "publication": entry.get("publication"),
            "archive": entry.get("archive"),
        }

    return normalized


def compare_inventories(current, previous=None):
    """Compare complete inventories without modifying inputs."""

    if not validate_inventory(current).complete:

        return RevisionResult(
            status="UNKNOWN",
            details=("Current inventory incomplete",)
        )

    if previous is None:

        return RevisionResult(
            status="BASELINE_REQUIRED"
        )

    if not validate_inventory(previous).complete:

        return RevisionResult(
            status="UNKNOWN",
            details=("Previous inventory incomplete",)
        )

    current_map = inventory_signature(current)
    previous_map = inventory_signature(previous)

    current_ids = set(current_map)
    previous_ids = set(previous_map)

    added = tuple(sorted(current_ids - previous_ids))
    removed = tuple(sorted(previous_ids - current_ids))

    changed = []
    details = []

    for cid in added:
        details.append(f"{cid}: catalogue added")

    for cid in removed:
        details.append(f"{cid}: catalogue removed")

    for cid in sorted(current_ids & previous_ids):

        old = previous_map[cid]
        new = current_map[cid]

        fields = sorted(
            field for field in old
            if old[field] != new[field]
        )

        if fields:

            changed.append(cid)

            for field in fields:
                details.append(
                    f"{cid}: {field} changed"
                )

    return RevisionResult(
        status=(
            "CHANGE_DETECTED"
            if added or removed or changed
            else "UNCHANGED"
        ),
        added=added,
        removed=removed,
        changed=tuple(changed),
        details=tuple(details),
    )
