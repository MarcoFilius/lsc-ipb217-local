# Install from a new doorbell

This guide assumes one LSC IPB217 battery doorbell with the exact tested
firmware, Home Assistant OS on an amd64 or aarch64 host, and a computer
(Windows, macOS or Linux) with Python 3.10+ and an SD card reader.
No USB serial or SPI clip is required for the normal installation.

## 1. Confirm the firmware before any modifications

1. Charge the doorbell using its normal supported charging method.
2. Take a spare readable microSD card, preferably a small FAT32 card.
   Back up everything on it before formatting, if formatting is needed.
3. While the bell is completely powered off, copy the **contents of
   compatibility/SD/** to the card root. The layout must be:
   `test_shell/compatibility.sh`. No other scripts or old request markers.
4. Safely eject, insert into the powered-off doorbell, and power on.
   Let it boot for about 20 seconds. If necessary ring once to wake.
5. Power off before removing the card. Open `lsc-compatibility.txt` on
   the PC. It must show the SDK text, both hashes listed in
   [DEVICE.md](DEVICE.md) and `MATCHED_EXECUTABLES`.
6. If there is no log, confirm the FAT32 card and exact folder layout.
   If the hook still does not run or a hash is different: stop. Do not
   use the main payload. A matching model name alone is not enough.
7. Save the check output privately. Remove the compatibility script before
   the full install. Only the intended diagnostic.sh should be present
   in the main test_shell directory.

## 2. Provision the stock Wi-Fi configuration

The ordinary V38.3 integration SD payload uses the stock firmware's
existing Wi-Fi connection. It does not enroll or change Wi-Fi.

**Already connected?** Skip enrollment; do not reset a working unit
merely to remove WAN access. Block the doorbell's Internet access while
preserving local networking.

**Factory-reset or not connected?** Follow the separate
[local enrollment guide](LOCAL_ENROLLMENT.md), now verified on the
reference IPB217. No LSC Smart Connect/Tuya app, vendor account or
doorbell WAN access is required. Capture your own private backup, generate
the native PARAM and SDK direct-mode card stages offline, run each once,
and verify association/DHCP/ping after a cold boot **without the
enrollment SD**. Use only a matching supported firmware and known
factory state. Do not attempt the enrollment scripts on an already
provisioned device. One previously used unit was tested; a second unit
has not been verified.

Use a 2.4 GHz WPA2-Personal IoT network. Verify the antenna is connected
if the device has been opened. Keep WAN blocked throughout local
enrollment and operation. Never upload the private backup, generated
enrollment stages or actual `wifi.txt`. The app-pairing route remains
an optional alternative for users who choose vendor onboarding; it may
require Internet and a vendor account, and is not cloudless enrollment.
Recheck both fingerprints if firmware changes.

In your DHCP/router/AP client list, locate the doorbell and create a
reserved IPv4 address. Also reserve the HAOS host's IPv4 address.
The current package expects one private /24 network (subnet mask
255.255.255.0) for HA and doorbell. Do not copy example addresses
blindly. Check for conflicts. Test ping while the doorbell is awake;
ping is expected to disappear during battery standby.

Keep the rest of HAOS's network access available for initial app build.
Always use a clean, generated integration SD after successful enrollment.

## 3. Generate your matching files on the PC

Download/extract the repository archive to a new directory. In PowerShell
(or your terminal), enter that directory and run:

```text
py -3 configure.py --ha-ip 192.168.50.10 --doorbell-ip 192.168.50.20 --ha-origin http://homeassistant.local:8123 --timezone cet
```

Change the addresses to **your** reserved values. On Linux/macOS use
`python3` in place of `py -3`. The optional HA origin is the exact
scheme, hostname/IP and port shown in your browser (no slash or path
after the host/port); it is used for the optional extended-view iframe.
Timezone choices: `utc` (default) or `cet` (Central European
CET/CEST including daylight saving). Other zones are not yet supported
by the guarded time script; use UTC until a suitable rule is validated.

The command creates `install/` and refuses to overwrite existing output.
It validates the private /24 network, changes **all** required text
settings and the four checked ARM IP comparisons in each speaker
receiver. No secrets or network contact; no admin rights are needed.
For repeated generation choose another output with `--output install-new`.

## 4. Install Mosquitto and Samba on HAOS

1. In Home Assistant Settings > Apps (older UI: Add-ons) > App store, install
   **Mosquitto broker** if you do not already have an MQTT broker. Start
   it and configure a dedicated valid MQTT user using supported settings.
   Use the MQTT integration under Settings > Devices & services to
   connect to the broker. Do not enable anonymous broker access.
2. Install/start the official **Samba share** app. Set its credentials and
   allow only the trusted management network in its options. On the PC,
   open `\\<HA-IP>\local_apps` (older HAOS: `\\<HA-IP>\addons`).
   You may alternatively use a trusted terminal app with /local_apps or /addons.
3. Copy the generated **install/HAOS/lsc_doorbell/** directory into the
   local apps share, including the directory name. Check the folder has
   config.yaml, Dockerfile and the Python modules directly inside it.
4. In the App store menu, reload/check for updates. Find the local
   `LSC Doorbell Local Bridge` app and install it (version 0.38.3).
   HAOS needs Internet on initial build for Alpine, MediaMTX and paho-mqtt.
5. Open the app's Configuration. **This is required on reinstalls too:**
   the app may not prompt for credentials when reinstalled. Explicitly
   enter or verify `mqtt_username` and `mqtt_password` there, never in
   GitHub. If optional settings are hidden, expose the optional settings
   or use the app configuration YAML editor (if available). These are
   the broker credentials, not the doorbell Wi-Fi or Samba password.
   `mqtt_host` defaults to your generated HA IP; if using another
   broker, set its actual host and port. Keep
   `discovery_prefix=homeassistant` unless your HA uses another prefix.
   Save and restart the app if already running. A reported MQTT connection
   rejection/authentication failure must be fixed here before continuing;
   do not reset or re-enroll the doorbell.
6. Keep default ports: RTSP 28554, WebRTC 28889 / ICE 28189;
   the SD clock requires WebRTC HTTP port **28889**. Keep WebRTC enabled
   for the dashboard and time sync. A different RTSP port is supported
   by bridge configuration (use the new VLC URL). TCP 8556 and 8560
   must be available. Configure recording_enabled=true and a suitable
   recording_min_free_mb (default 2048 MiB).
7. Save, start and open Logs. Expect:
   ```text
   V38.3 listening <HA-IP> TCP 8556 / 8560; RTSP 28554
   MQTT connected; publishing discovery
   ```
   Also expect MediaMTX RTSP and WebRTC startup. If the bridge fails to
   bind or MQTT fails, resolve it before touching the device SD.

Official documentation:
- https://www.home-assistant.io/common-tasks/os/
- https://contributors.home-assistant.io/apps/first-app/
- https://www.home-assistant.io/integrations/mqtt/

## 5. Prepare the complete SD card

1. Power off the doorbell. Back up any existing SD contents privately.
   Use a fresh FAT32 card or remove old project scripts/markers from the
   card after backup. Keep compatibility and enrollment cards separate. Never combine enrollment and integration scripts.
2. Copy **everything inside generated install/SD/** to the card root.
   Do not copy an outer SD folder, ZIP, source code, tests or HA files.
   The main entry must be `test_shell/diagnostic.sh`.
3. Verify `receiver_ip.txt` contains your HA address, plus the supplied
   helper files, request markers and `v271_timezone.txt`. Nothing in
   this payload needs your Wi-Fi password.
4. Safely eject. Insert while the bell is powered off, then power on.
5. Watch HA bridge Logs. Expect an EVENT power_on, AV connected,
   AV startup and MediaMTX publishing. In VLC open
   `rtsp://<HA-IP>:28554/doorbell` using RTSP over TCP while awake.
   You should see live video and hear the bell microphone. The first
   few seconds may show 1970 before clock sync.
6. In HA Settings > Devices & services > MQTT, find the LSC Doorbell
   device and its entities. Do not change settings yet. Let the device
   go back to sleep normally.

The SD payload contains an app_boot and app_media hash check and further
per-feature runtime guards. If those fail, power off and remove the
card; do not disable validation. See [OPERATIONS.md](OPERATIONS.md).
For a narrower first trial you may disable optional SD control workers
by renaming v352_request.txt, v371_request.txt, v361_capture_request.txt
and v30_request.txt to names ending .disabled before inserting; this
retains the baseline AV pair, time and battery logic. Restore markers
only while powered off after the basic tests. Default HA requested values
do not force a PIR change, timestamp remains Native, PIR window defaults 25.

## 6. Dashboard & notification

1. In HA Settings > Dashboards, add a new dashboard, title LSC Doorbell,
   URL slug **lsc-doorbell**. Open it.
2. Choose Edit dashboard > menu > Raw configuration editor. Paste the
   complete generated `install/home-assistant/dashboard.yaml`.
   Save. The Live tab path is /lsc-doorbell/live. If you already have a
   customized dashboard, merge individual cards instead of overwriting it.
3. Create a new automation: Settings > Automations & scenes >
   Create automation > Create new automation > menu > Edit in YAML.
   Paste `install/home-assistant/ring_notification.yaml`. Save and enable.
   No phone app or mobile notification action is required.
4. Check entity IDs in Settings > Devices & services > Entities. The
   default names are shown in the YAML; if HA assigned different IDs
   (duplicates or previous renames), update the dashboard and automation
   to match. In particular the image must match
   `image.lsc_ipb217_ring_snapshot`.
5. Use your HA dashboard from the trusted LAN, with browser audio
   permitted. An HTTPS HA page may block the HTTP WebRTC iframe as
   mixed content. The default approach is plain local HTTP; do not
   weaken browser security or expose it publicly. Use VLC or your
   trusted direct LAN WebRTC URL for diagnosis.

## 7. Acceptance checks, in this order

Allow sleep (ping/IR/stream stop) between tests.

| Test | Expect |
| --- | --- |
| Local enrollment only: cold boot with no SD | DHCP address and awake LAN ping; WAN remains blocked |
| Bridge install/reinstall | MQTT connected; publishing discovery |
| Power on | EVENT power_on, live H.264 + microphone audio, correct date after synchronization, recording |
| PIR wake | EVENT motion, video/recording, no ring notification |
| Ring from standby | EVENT button, one HA notification, a new JPEG and updated dashboard snapshot |
| After ring then sleep | Media receiving disconnected; snapshot stays visible |
| Ring while PIR awake | Additional button event; possible longer awake reservation |
| Speaker test while awake | Three audible tones, no remote wake |
| Battery | Last-known voltage, percent and power status after wake |
| PIR Low/Medium/High | Selected value requested on next natural wake, readback/status; no forced write on unfamiliar baseline |
| Recording window | Compare 25 and 45 second settings across PIR-only wakes; actual duration varies |
| Timestamp off/on | On next wake, overlay disappears/returns; first frames may still show native overlay |
| Darkness | Native automatic IR/night vision, unchanged |
| WAN blocked | Repeat PIR/ring/media tests, verify sleep |

Do not judge battery operation while continually triggering the PIR or using
the optional extended viewer. Make sure the unit truly sleeps between tests.
Only enable changed settings when the initial tests are normal.

## 8. Rollback

Power off and remove the SD or remove the main v26_request.txt marker while
the card is in the PC. Stop the HA bridge and disable the automation if
desired. No flash reprogramming should be needed. Restore your old SD backup
if applicable. RAM-only changes disappear on reset, but the native firmware
may have persisted PIR preference; restore preferred sensitivity via a
verified setting before rollback if necessary. Removing the integration SD
does not undo persistent local Wi-Fi enrollment. Re-enrollment after a reset requires a fresh matching factory
backup; do not retry an old commit card or blindly restore raw flash.
Disable WAN block only if you expressly want to return to the cloud service.
