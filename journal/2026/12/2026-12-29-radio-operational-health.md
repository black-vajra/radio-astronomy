# 2026-12-29 — Radio astronomy operational health

## Purpose

Verify Pavilion radio astronomy automation, unattended service
persistence and communication with the canonical Z890 Rubin/Fink
research environment.

All operational diagnostics were read-only. No radio acquisition
services, scientific databases or acceptance criteria were modified.

## Scheduled acquisition services

All times are Eastern Standard Time.

| Service | Execution interval | Result |
|---|---|---|
| Orville metadata | 11:02:03–11:02:14 | SUCCESS |
| ASKAP metadata | 10:35:03–10:35:04 | SUCCESS |
| ASKAP release watch | 10:45:03–10:45:06 | SUCCESS |

All three services returned exit status zero.

Scheduled timers remained operational.

User service persistence was verified with Linger=yes.

Successful execution establishes local automation health,
not necessarily availability of new external observations.

## Inter-host communication

Established unattended SSH channels were independently tested.

| Connection | Result | SSH command duration |
|---|---|---:|
| Z890 to Pavilion via WireGuard | PASS | 3.216 s |
| Z890 to Pavilion via LAN | PASS | 0.181 s |
| Pavilion to Z890 via LAN | PASS | 0.160 s |

These measurements include SSH authentication and remote command
execution. They are not direct network-latency measurements.

The LAN remains the preferred path for local research transfers
where available.

The Pavilion-to-Z890 path required by coordinated research and
failover workflows was verified at the SSH connectivity level.
Application-level failover execution was not tested.

## Diagnostic engineering corrections

### Established SSH configuration

An initial reverse-connectivity diagnostic used a generic hostname
and the default SSH port rather than the established SSH alias.

The resulting connection refusal was a diagnostic error and did
not establish an infrastructure failure.

Future diagnostics must use the existing configured aliases,
authenticated identities and service ports.

Do not assume the default SSH port.

### Noninteractive systemd user services

Initial remote systemctl --user commands failed because the
noninteractive SSH environment lacked the user runtime and
D-Bus session variables.

For this deployment, the validated diagnostic context is:

    export XDG_RUNTIME_DIR="/run/user/$(id -u)"
    export DBUS_SESSION_BUS_ADDRESS="unix:path=$XDG_RUNTIME_DIR/bus"

Subsequent user-service queries succeeded.

An unavailable diagnostic bus must not be interpreted as evidence
that an acquisition service has stopped.

### Nested SSH input handling

A nested SSH command consumed the remaining standard input of
an enclosing remotely executed diagnostic script.

Future nested SSH commands should use ssh -n when no standard
input is required, or explicitly redirect standard input.

## Scientific evidence continuity

RAD-RUBIN-003 evidence directories were present for:

- SIMBAD
- CASDA
- MAST
- MeerKAT
- MWA

Directory presence was verified. Individual scientific payloads,
fingerprints and associations were not revalidated during this
checkpoint.

No new external acquisition requests or scientific referrals
were issued by these diagnostics.

## Resource health

- Pavilion uptime: approximately 61 hours.
- Available memory: approximately 11 GiB.
- Available root filesystem capacity: approximately 234 GiB.
- Z890 research storage: approximately 385 GiB available.

## Implications for ongoing reporting

Future operational reporting should distinguish:

- Scheduled execution success from external data availability.
- Diagnostic transport errors from service failures.
- SSH connectivity from application-level transfer validation.
- Evidence directory presence from scientific evidence validation.

Maintain independent Rubin and Radio Astronomy acquisition,
database and reporting responsibilities.

## Checkpoint conclusion

Scheduled radio astronomy automation and established inter-host
communication channels passed the operational checks performed.

No corrective intervention to radio acquisition services
was required.
