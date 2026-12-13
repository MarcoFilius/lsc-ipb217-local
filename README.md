# LSC IPB217 Local Doorbell for Home Assistant

Community proof of concept: use a battery-powered LSC Smart Connect IPB217
video doorbell locally with Home Assistant OS (HAOS), without replacing its
factory firmware or relying on Tuya cloud services during normal operation.

**Stable tested baseline:** bridge V38.3 (0.38.3), with SD V36.1 plus V37.1
timestamp control and V30 bounded awake-window support. Tested on one
physical IPB217 running firmware **6.9.46**, build **2026-08-03**.
Only one physical doorbell is available to the developer. There is no
second device on which to test a factory-state installation. Initial
onboarding using the vendor app is the documented route; completely
offline factory-state onboarding is unverified.

This publication bundle adds a configuration generator and an extra
compatibility guard. The consolidated package and new network profile
generator have passed local tests but have not been tested together on
physical hardware from a fresh installation. Other models/firmware are
unsupported. Community reports on matching units are welcome.

## Identify the device

<img src="docs/images/retail-box-front.jpg" width="300" alt="Retail box for the LSC Smart Connect rechargeable 1296p video doorbell">

**Retailer: Action · Article no. 3229532 · Native model: IPB217.**
The box advertises 1296p HD, 2.4 GHz Wi-Fi and a separate plug-in chime.
See the [specification panel and firmware checks](docs/DEVICE.md).
Matching the packaging or article number alone is not sufficient:
the two native executable fingerprints must also match.

## What works

| Feature | Status |
| --- | --- |
| Local live H.264 video and microphone audio | Tested |
| PIR and button-wake events, ring while awake | Tested |
| Native battery standby and event-driven streaming | Tested |
| Automatic MP4 video + audio recordings on HA | Tested |
| Battery level estimate, voltage and charging status | Tested |
| PIR sensitivity Low / Medium / High | Tested on matching native configuration |
| PIR monitor awake-window selection | Tested; actual clip duration varies |
| Local clock synchronization and timestamp overlay control | Tested |
| Native automatic IR/night vision | Unchanged; works natively |
| Latest ring snapshot, HA-only persistent notification | Tested |
| Speaker test tones (HA -> bell) | Tested |
| Optional explicit extended-view session | Tested; not in default dashboard |
| Full duplex microphone talk-back through HA | Not implemented |
| Remote wake while asleep / always-on streaming | Not implemented |
| Recording/snapshot retention cleanup | Not implemented |

No mobile push is configured. The notification panel contains a link to the
authenticated HA image entity, not an inline photo. Old notifications
link to the **latest** snapshot; original stills are archived separately.

## Start here

1. Read [compatibility and firmware information](docs/DEVICE.md).
2. Read the complete [first-install instructions](docs/INSTALL.md).
3. Use the read-only compatibility SD first; confirm the **two exact
   executable fingerprints** before enabling the main installation.
4. Reserve the doorbell's IP and HA's IP on your own private /24 LAN.
5. Generate your own files offline using Python 3.10+; for example:

   ```sh
   python configure.py --ha-ip 192.168.50.10 --doorbell-ip 192.168.50.20 --timezone cet
   ```

   On Windows, use `py -3` instead of `python` if needed. Replace both
   example addresses with your actual reserved addresses; these are not
   universal defaults. For UTC, omit `--timezone cet`. No Wi-Fi or MQTT
   password belongs in this command or repository.

6. Install the generated HAOS app before the generated SD files; then
   install the supplied dashboard and HA-only notification automation.
7. Validate power-on, PIR wake, button wake, audio, recording, snapshot,
   clock and normal return to sleep.

**Do not copy the template directly to your SD.** Use the generated
`install/` folder. The original project used a different network;
the public template uses illustrative addresses and the configurator
updates both source-IP filtering and the embedded speaker allowlist.

## Files

| Path | Purpose |
| --- | --- |
| `configure.py` | Generates matching SD, HAOS and dashboard configuration |
| `compatibility/SD/` | Read-only compatibility test; use alone first |
| `template/SD/` | Complete SD payload, not an incremental patch |
| `template/HAOS/lsc_doorbell/` | HAOS app source, container build and options |
| `template/home-assistant/` | Clean dashboard and HA-only notification automation |
| `source/` | ARM helper builders and original AV helper C sources |
| `tests/` | Offline regression tests (mock MQTT, real local AV/FFmpeg tests) |
| `docs/` | Device, install, implementation, troubleshooting, release notes |
| `SHA256SUMS` | Checksums for the published files |

## Important limitations and security

- One compatible doorbell per bridge/MQTT namespace. Multiple units on one
  broker need separate names/ports/topic identities, not supported by this release.
- Wi-Fi uses the stock firmware's stored network. Initial setup using the
  vendor app once is the documented route; fully cloud-free factory-state
  Wi-Fi provisioning has **not** been established for this release.
- Block doorbell WAN after provisioning, while allowing its LAN connection
  to HA. HAOS itself needs Internet access to build the add-on initially.
- Video/audio and local control transport are designed for a trusted
  isolated LAN, not for the public internet. IP checks are not encryption
  or strong authentication. Do not port-forward the bridge.
- Firmware-specific memory layout checks are deliberate. Do not remove
  them or attempt another firmware just because the device looks similar.
  Some controls perform guarded live RAM changes. Nothing writes directly
  to flash, but stock firmware may persist some settings.
- The native test hook runs SD scripts with device privileges. Use only
  trusted SD contents; remove the card when not needed. Experiment at your
  own risk, keep backups, and stop if video, native chime or sleep fails.
- Recordings, snapshots and diagnostic logs accumulate. Monitor storage;
  the reserve check is not storage rotation or a guarantee against filling.
- No proprietary flash dumps, vendor executables, original filesystems,
  Tuya identities, personal media, or real Wi-Fi/MQTT credentials are
  included. The project maintainer has a complete 8 MiB factory-state
  firmware dump, taken before the device was registered, but cannot
  include it in this public repository because permission to redistribute
  proprietary firmware has not been established and it may contain
  device-specific data. No recovery image is necessary for SD-based
  installation.

## More documentation

- [Device and firmware](docs/DEVICE.md)
- [Fresh installation](docs/INSTALL.md)
- [Technical implementation](docs/IMPLEMENTATION.md)
- [Operation and troubleshooting](docs/OPERATIONS.md)
- [Release and publication checklist](docs/RELEASE.md)
- [ARM helper source and reproducibility](source/README.md)

This is an independent hobby project, not an official LSC, Tuya, or Home
Assistant product. Project-created code and documentation are [MIT licensed](LICENSE). See
[third-party notices](THIRD-PARTY-NOTICES.md) for exclusions. Use only hardware, networks and media you own or are
authorized to manage.
