# Solace Settings

Settings are stored in `~/.solaceconfig.json`. Solace loads them on startup and writes any changes immediately when you use the `/settings` command.

Run `/settings` inside Solace to see the available subcommands. Each option performs a single action:

- **password** – enable or disable the startup password. When enabled you are prompted to supply it each time Solace starts. The password hash, salt and encryption seed are stored in the config.
- **voice** – toggle text-to-speech (`tts`) and speech recognition (`stt`). Additional Python packages are required for these features. Solace reminds you to restart so the engines can be reloaded.
- **tone** – choose between `friendly`, `quiet` or `verbose` responses for `/mimic`.
- **alias** – update the stored launcher name. Re-run `install.py --alias <name>` to regenerate the shell launcher if desired.
- **backup** – trigger the same encrypted archive creation as `/backup`. Use `--dry-run` to preview the target path.
- **restore <archive>** – restore an encrypted journal into an empty journal using its original configuration and password, if enabled. Quote paths with spaces.
- **info** – print the config path, current version and all known storage paths.
- **fallback <mode>** – set the fallback behaviour (`apologise`, `gentle`, `encourage`) used when `/mimic` cannot match a trigger.

The `sync` block in `~/.solaceconfig.json` controls pluggable backends. Networked backends (S3 or WebDAV) stay disabled by default until you set `enabled` to `true` and provide credentials. Dry-run mode defaults to `true` and must be switched off before real archives are written. Backups and sync never bundle configuration or an unwrapped journal. See the [recovery instructions](../README.md#backup-and-sync) before backing up your data.

Storage directories defined in the config are created automatically. **Do not
delete the configuration to troubleshoot Solace.** It may hold recovery key
material required to read your encrypted journal and past backups. Store a
secure copy away from shared or synced archives. An export is not an encrypted
backup.
