## TL;DR – Local setup, including after factory reset

> **New unified project:** [LSC Camera Local](https://github.com/MarcoFilius/lsc-camera-local) supports IPB217 and IPC271 with a shared Home Assistant bridge. Choose the IPB217 device package if you only own the doorbell. The legacy standalone bridge below remains available for rollback. Do not run both bridges simultaneously. The unified first release is a beta.

**New: app-free Wi-Fi enrollment has been verified on the reference IPB217.**
A factory-reset doorbell can now join your own Wi-Fi with its stock firmware,
without LSC Smart Connect, Tuya, a vendor account or doorbell Internet access.
If your doorbell is already connected to Wi-Fi, skip enrollment and keep
its existing network configuration.

### 1. Download and check compatibility

- Download this repository using Code > Download ZIP.
- Extract the ZIP on your computer.
- Run the SD card compatibility check described in
  [the installation guide](docs/INSTALL.md#1-confirm-the-firmware-before-any-modifications).
- Continue only if both executable fingerprints match.

### 1a. Factory-reset doorbell only: enroll locally

- Keep the doorbell's WAN access blocked from the start; use your own 2.4 GHz WPA2 network.
- Capture your own private factory-state backup using the supplied backup SD.
- Create a private two-line `wifi.txt` (SSID and password) and run the offline
  enrollment preparer. It generates two SD stages.
- Run the native PARAM save, then the SDK direct-mode save, checking both
  success logs. Remove the enrollment SD and cold boot.
- Confirm the doorbell receives a DHCP address and responds to ping while awake.
- Follow the [complete local enrollment guide](docs/LOCAL_ENROLLMENT.md)
  before proceeding. No app pairing is required.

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

### 3. Install the Home Assistant bridge

- Make sure Mosquitto and Samba are installed and running.
- Copy `install/HAOS/lsc_doorbell/` into the HAOS `local_apps` share.
- Reload the Home Assistant App store.
- Install **LSC Doorbell Local Bridge**.
- **Fresh install or reinstall:** explicitly open the app's Configuration and
  enter/check `mqtt_username` and `mqtt_password`. A reinstall may not
  prompt for credentials; missing credentials cause MQTT authentication failure.
  These are your broker credentials, not doorbell Wi-Fi credentials.
- Start the app and verify that MQTT connects successfully.

### 4. Prepare the SD card

- Power off the doorbell.
- Copy the contents of `install/SD/` to the root of a clean FAT32 microSD card.
- Insert the card and power on the doorbell.
- Check the bridge logs for incoming events and video.

### 5. Install the dashboard

- Create a new Home Assistant dashboard.
- Paste `install/home-assistant/dashboard.yaml` into its raw configuration editor.
- Create an automation using `install/home-assistant/ring_notification.yaml`.

### 6. Go local!

Keep the doorbell's Internet access blocked at your router while
preserving local network access to Home Assistant. For already-paired
units, block WAN if you have not done so yet.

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
**Factory-reset acceptance (22–23 December 2026):** the same physical
reference doorbell was factory-reset, enrolled using the local-only
backup/PARAM/SDK stages, and successfully reached its LAN with no
enrollment card inserted, no app pairing and WAN blocked. The owner
then completed the V38.3 installation; the bridge reinstallation
required manually restoring MQTT credentials.

The media/HA bridge remains V38.3. The new offline enrollment preparer
packages the previously tested stages, without publishing private
device data. One previously used reference unit was tested; a second
or never-enrolled unit and a single-boot installer are not yet verified.
Other models/firmware are unsupported. Community reports on matching
units are welcome.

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
| Factory-reset enrollment without vendor app or cloud | Tested on one matching reference unit; native Wi-Fi persists without SD |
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
4. For a factory-reset unit, complete [local enrollment](docs/LOCAL_ENROLLMENT.md)
   and check native Wi-Fi with the enrollment SD removed. Skip if already
   connected. Reserve the doorbell's IP and HA's IP on your own private /24 LAN.
5. Generate your own files offline using Python 3.10+; for example:

   ```sh
   python configure.py --ha-ip 192.168.50.10 --doorbell-ip 192.168.50.20 --timezone cet
   ```

   On Windows, use `py -3` instead of `python` if needed. Replace both
   example addresses with your actual reserved addresses; these are not
   universal defaults. For UTC, omit `--timezone cet`. No Wi-Fi or MQTT
   password belongs in this command or repository. Keep enrollment credentials
   in your private local `wifi.txt` only.

6. Install the generated HAOS app before the generated integration SD
   files; explicitly enter/check MQTT credentials, including on reinstall.
   Verify MQTT connects before continuing. Install the supplied dashboard
   and HA-only notification automation.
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
| `enrollment/` | Local-only factory backup, PARAM and SDK enrollment; PC preparer and helper source |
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
- Wi-Fi uses stock firmware and persistent private network configuration.
  App-free enrollment is supported for the exact reference factory state;
  it is a one-shot, guarded procedure. Already-connected users need not reset.
- Block doorbell WAN before local enrollment and keep it blocked, while
  allowing DHCP and LAN access to HA. HAOS itself may need Internet for
  the initial app build and PC dependencies must be available.
- Video/audio and local control transport are designed for a trusted
  isolated LAN, not for the public internet. IP checks are not encryption
  or strong authentication. Do not port-forward the bridge.
- Firmware-specific memory layout checks are deliberate. Do not remove
  them or attempt another firmware just because the device looks similar.
  Some integration controls perform guarded live RAM changes. The optional
  enrollment writes persistent Wi-Fi configuration using the native PARAM save
  and scoped mounted SDK database writes; no raw flash programming, installed
  executable patch or firmware replacement. Do not interrupt writes.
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
  device-specific data. For factory-reset enrollment, capture and retain
  your own private backup using the supplied read-only script. The generated
  provisioning cards and recovery folders also contain private data: do not
  commit or share them.

## More documentation

- [Device and firmware](docs/DEVICE.md)
- [Fresh installation](docs/INSTALL.md)
- [Local factory-reset Wi-Fi enrollment](docs/LOCAL_ENROLLMENT.md)
- [Technical implementation](docs/IMPLEMENTATION.md)
- [Operation and troubleshooting](docs/OPERATIONS.md)
- [Release and publication checklist](docs/RELEASE.md)
- [ARM helper source and reproducibility](source/README.md)

This is an independent hobby project, not an official LSC, Tuya, or Home
Assistant product. Project-created code and documentation are [MIT licensed](LICENSE). See
[third-party notices](THIRD-PARTY-NOTICES.md) for exclusions. Use only hardware, networks and media you own or are
authorized to manage.
