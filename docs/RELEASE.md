# Release notes and publication checklist

## Candidate v0.38.3

Physical reference unit: single LSC IPB217, 6.9.46 / build 2026-08-03.
V38.3 reference bridge fixed retained historical snapshot availability;
user verified new JPEG after ring from standby, correct timestamp, visible
dashboard card. The stable SD combination is V36.1 full SD with V37.1
timestamp worker and V27.2 corrected time sync. Prior confirmed behavior:
live video/audio, native sleep/wake, ring edge/boot distinction, HA storage,
battery telemetry, PIR selection, timed motion window and speaker test.
This is the tested reference baseline, not a certification for other units.

Publication-only changes:
- Combined the SD and HA sources into a single clean template.
- Replaced specific development network addresses with illustrative private
  addresses and introduced offline configurable private-/24 generation.
- Added read-only compatibility SD and top-level app_media fingerprint check.
- Removed unused V35/V35.1 legacy workers and V29.1 fallback hold experiment;
  baseline media helpers remain for V30-disabled fallback.
- Defaulted the public template clock timezone to UTC; CET remains optional.
- MIT license selected for project-created materials; third-party rights excluded.
- Added metadata-free owner-supplied retail box photos and labelled specifications.
- No new device functionality. Dashboard remains the clean HA-only version.

## Validation

The configuration generator was tested with private address profiles from all
three RFC1918 ranges, swapped sample IPs, malformed/unusable networks,
existing output refusal and exact four-word ARM compare mutation. Text
network config, LAN filters and dashboard URLs are checked.
The original bridge regression scripts were run with mocked MQTT, loopback
HTTP, real FFmpeg/ffprobe media conversion, AV wire parsing and snapshot tests.
Nineteen generated/derived project ARM helpers were rebuilt and compared
byte-for-byte. Shell syntax checks passed. The synthetic tone file was
verified as a three-tone test sample, not recorded speech.

## Factory-reset local enrollment update (22–23 December 2026)

The reference IPB217 was factory-reset; its own backup capture (v0.2.2),
native PARAM-only persistence (v0.3) and SDK direct-mode persistence (v0.4)
completed on hardware. The owner confirmed LAN ping after cold boot
without enrollment SD, with WAN blocked and no vendor app pairing.
The owner completed the V38.3 installation; the bridge reinstall required
manually setting the MQTT user/password. See [LOCAL_ENROLLMENT.md](LOCAL_ENROLLMENT.md).
All three physically exercised SD stages are retained separately. The
new PC wrapper builds the two commit cards in one command, using the
owner's local backup and network credentials; the wrapper is host-tested
but has not been rerun as a combined package on a second physical test.
No bridge code or installed executable changes are necessary.

Only one previously used physical unit is available to the developer.
No second or never-enrolled unit, new firmware, or unattended single-boot
installer is validated. Do not claim universal compatibility. Keep the
bridge version at 0.38.3 and identify the new staged enrollment as its
own feature; the ordinary integration SD is unchanged.

## Before publishing the update

1. Review the README and MIT LICENSE, copyright attribution and
   third-party notices before publishing.
2. Apply only the reviewed clean tree changes to the existing repository.
   Never push the old private development workspace or its history. Do not include install/,
   private backups, recordings, logs, actual router setup, credentials,
   private app screenshots, or vendor firmware. Only the reviewed retail packaging
   photos and privacy-blurred HA dashboard screenshot are intentional public
   image assets. Never publish generated
   enrollment stages, real wifi.txt, private backups, key or recovery folders.
3. Check the SHA256SUMS inventory, inspect the staged file list and
   run a credential scan before making any commit public.
   .gitignore is a precaution, not a credential sanitizer.
4. Review the changed files against the existing repository. Label the
   staged local enrollment experimental, single-build compatibility,
   distinct from the stable V38.3 media bridge. Attach only a clean
   publication tree, not a generated owner-specific installation, private
   enrollment package or original flash dump.
5. Ask contributors to report the two native executable fingerprints and
   sanitized symptoms, not full dumps, device identities or recordings.
6. Optional next milestones (not completed): broader firmware support,
   a single-boot local enrollment installer, full HA talkback, automatic
   storage retention.

This update is prepared for the owner's review. No changes were pushed to
GitHub by the assistant.

## Unified project

The successor is [LSC Camera Local](https://github.com/MarcoFilius/lsc-camera-local). The unified 0.1.0 beta was physically tested with one IPB217 doorbell and one IPC271 solar camera simultaneously, including independent recording durations. This legacy repository retains its existing standalone bridge; the app version and protocol are unchanged by this documentation update. The new unified app and the standalone app must not run concurrently.
