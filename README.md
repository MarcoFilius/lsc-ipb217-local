> **Recommended bridge: LSC Camera Local (unified beta)**
>
> [LSC Camera Local](https://github.com/MarcoFilius/lsc-camera-local) is the
> preferred Home Assistant bridge for IPB217 doorbells and IPC271 solar cameras.
> Each model has its own setup guide and dashboard, with an optional combined
> dashboard. This repository remains the standalone IPB217 reference and
> rollback option. Do not run both bridges simultaneously.

## TL;DR – Already paired with Tuya or LSC Smart Connect?

If your doorbell is already connected to Wi-Fi and you have
Home Assistant OS running, installation is relatively simple.

### 1. Download and check compatibility

- Download this repository using Code > Download ZIP.
- Extract the ZIP on your computer.
- Run the SD card compatibility check described in
  [the installation guide](docs/INSTALL.md#1-confirm-the-firmware-before-any-modifications).
- Continue only if both executable fingerprints match.

### 2. Generate your installation files

Make sure both Home Assistant and the doorbell have reserved
IP addresses on the same private /24 network.

With Python 3.10 or newer installed, open a terminal in the
extracted project folder and run:

```sh
python configure.py --ha-ip 192.168.1.10 --doorbell-ip 192.168.1.20 --timezone cet
```

Replace the example IP addresses with your own.
Use `--timezone utc` if CET/CEST is not appropriate.

This creates a personalized `install/` folder.

### 3. Install the Home Assistant bridge (unified bridge preferred)

**New installations should use [LSC Camera Bridge](https://github.com/MarcoFilius/lsc-camera-local) (unified beta).**
It supports IPB217 on its own or together with an IPC271 solar camera.

- Make sure Mosquitto and HA's MQTT integration are running.
- Add https://github.com/MarcoFilius/lsc-camera-local to the Home Assistant
  app-store repositories and install **LSC Camera Bridge**.
- Follow the [unified installation guide](https://github.com/MarcoFilius/lsc-camera-local/blob/main/docs/INSTALL.md).
  Enable the doorbell and set the matching HA/doorbell LAN addresses;
  leave the IPC271 camera list empty if you only have a doorbell.
- Enter your MQTT credentials in the app configuration, then start the app
  and verify that MQTT connects successfully.

If you prefer the legacy standalone bridge, use the app in
`install/HAOS/lsc_doorbell/` via the local app directory as described in
the original installation guide. It remains a fallback. Stop the old bridge
before starting the unified app. Never run both at the same time.

### 4. Prepare the SD card

- Power off the doorbell.
- Copy the contents of `install/SD/` to the root of a clean FAT32 microSD card.
- Insert the card and power on the doorbell.
- Check the bridge logs for incoming events and video.

### 5. Install the dashboard

- Create a new Home Assistant dashboard.
- For the unified bridge, use its [standalone doorbell dashboard](https://github.com/MarcoFilius/lsc-camera-local/blob/main/dashboards/doorbell.yaml),
  following the unified guide for address and entity ID mapping.
- For the legacy bridge, use `install/home-assistant/dashboard.yaml` and
  the existing `install/home-assistant/ring_notification.yaml` automation example.

### 6. Go local!

Block the doorbell's Internet access at your router while
preserving local network access to Home Assistant.

Test the ring button, PIR detection, live video, audio,
recordings and snapshots. Verify that the doorbell returns
to standby to preserve battery life.

That's it! No soldering, UART, firmware flashing or additional
hardware required for a compatible device.

For troubleshooting and more detailed instructions, see the
[complete installation guide](docs/INSTALL.md).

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

## Home Assistant dashboard

The dashboard provides local live video, battery monitoring,
ring events, snapshots, PIR sensitivity and recording controls.

![Home Assistant dashboard](docs/images/ha-dashboard.png)

*Camera snapshot blurred for privacy.*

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
