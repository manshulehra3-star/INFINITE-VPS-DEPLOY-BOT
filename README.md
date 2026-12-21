# INFINITE CORE VPS BOT

Python Discord slash-command bot scaffold for a single Ubuntu 24.04 host.

## Included
- `/help` premium category embed
- `/create-vm` selector for KVM, LXC and Docker (admin-triggered, includes target Discord user)
- `/my-vms`, `/vm-power`, `/vm-delete`
- `/system-info`, `/vm-usage`, `/network-info`, `/storage-info`, `/firewall-status`
- `/admin-add`, `/admin-remove`, `/admin-list`, `/setup`
- Owner DM notification after successful create (best effort)
- SQLite persistence

## Important deployment notes
This is a single-host starter implementation, not a Proxmox cluster manager. KVM, LXC and Docker have different resource models and setup requirements. Docker containers are not full VMs. The create command currently expects an existing local KVM ISO/disk path, and an installed LXC template environment. Review `adapters.py` and adapt storage/network/image provisioning before exposing it to customers.

The terminal feature is intentionally disabled by default. `/console-access` only performs an allowlist-gated request and does NOT run arbitrary shell commands. Do not expose unrestricted root shell through Discord. A secure production terminal needs a separate jailed command runner, per-user authorization, command auditing, timeouts, output limits and explicit dangerous-command policy.

## Install on fresh Ubuntu 24.04
1. Create a Discord application and bot in the Discord Developer Portal. Enable applications.commands and invite it with bot + applications.commands scopes.
2. Upload/extract this folder to `/opt/infinite-core-vps-bot`.
3. Edit `.env`:
   - `DISCORD_TOKEN`: bot token
   - `BOT_OWNER_ID`: your numeric Discord user ID
   - `GUILD_ID`: optional test server ID (instant command sync)
4. Run:
   ```bash
   chmod +x install.sh
   ./install.sh
   nano .env
   .venv/bin/python run.py
   ```
5. For systemd:
   ```bash
   sudo cp infinite-core-bot.service /etc/systemd/system/
   sudo systemctl daemon-reload
   sudo systemctl enable --now infinite-core-bot
   sudo journalctl -u infinite-core-bot -f
   ```

## Admin management
- Only `BOT_OWNER_ID` can run `/admin-add`, `/admin-remove`, and `/setup`. Added admins are accepted by the bot admin check.
- Admin role IDs can also be listed in `ADMIN_ROLE_IDS` as comma-separated numeric IDs.
- `/admin-list` shows additional database admins. Database admins and the configured admin role are accepted by the admin check.

## Safety
- Run only on a host you control.
- Do not share `.env` or bot token.
- Keep firewall SSH access intact before enabling UFW.
- Back up VM disks before destructive operations.
