# exec module

`exec <command>` emails a one-time password (`PASSWORD: <pw>`); paste that line back to run the
command as root (`sudo bash -c`). Three wrong tries and the password expires.

Enable on a host only if you want it: symlink `exec` and `PASSWORD:` into `scripts/`, put
`exec.conf` (from `exec.conf.example`, mode 0600) in `$TELEGRAMBOT_STATE_DIR`, and give the bot
user `sudo bash`. Arguments arrive split on whitespace, so runs of spaces collapse to one.
