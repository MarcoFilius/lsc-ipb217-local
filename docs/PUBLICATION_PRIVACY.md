# Publication privacy

Keep all device-specific inputs and generated outputs outside this repository.
Never publish private flash dumps, original vendor firmware executables,
actual WLAN/MQTT credentials, device identity data, keys, native database
records, private recovery files, personal video/audio or raw capture logs.

- Use a fresh, reviewed source checkout for each release.
- Keep generated SD directories and actual HA configuration on the owner's
  computer, outside the public source tree. Do not upload whole SD archives.
- Include only the reviewed project-created source, assets and explicitly
  inventoried redistributable helpers; preserve their license notices.
- Check staged file paths and content before committing. A .gitignore file
  does not remove previously tracked files or erase Git history.
- Verify release checksums and recheck the complete ZIP contents.
- Keep sensitive platform research private and use responsible disclosure
  for security concerns. For GitHub issue reports, share only sanitized
  symptoms, model identifiers and compatibility fingerprints.

The legacy app remains available for rollback. The unified beta will be
published separately after validation. Run only one bridge on a given
configuration, and keep camera services restricted to the trusted local LAN.
