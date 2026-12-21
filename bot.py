import os
import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN", "").strip()
OWNER_ID = int(os.getenv("BOT_OWNER_ID", "0") or 0)
GUILD_ID = int(os.getenv("GUILD_ID", "0") or 0)

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)

async def is_admin(interaction: discord.Interaction) -> bool:
    if interaction.user.id == OWNER_ID and OWNER_ID:
        return True
    allowed = {int(x) for x in os.getenv("ADMIN_ROLE_IDS", "").split(",") if x.strip().isdigit()}
    from db import list_admins
    if interaction.user.id in await list_admins():
        return True
    saved_role = await get_setting("admin_role_id")
    if saved_role and any(role.id == int(saved_role) for role in getattr(interaction.user, "roles", [])):
        return True
    return any(role.id in allowed for role in getattr(interaction.user, "roles", []))

async def get_setting(key: str):
    from db import get_setting as _get_setting
    return await _get_setting(key)

async def admin_check(interaction: discord.Interaction) -> bool:
    if not await is_admin(interaction):
        if not interaction.response.is_done():
            await interaction.response.send_message("You don't have permission to use this command.", ephemeral=True)
        return False
    return True

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user} ({bot.user.id})")
    try:
        if GUILD_ID:
            guild = discord.Object(id=GUILD_ID)
            bot.tree.copy_global_to(guild=guild)
            synced = await bot.tree.sync(guild=guild)
        else:
            synced = await bot.tree.sync()
        print(f"Synced {len(synced)} slash commands")
    except Exception as exc:
        print(f"Command sync failed: {exc}")

@bot.tree.command(name="help", description="Open the INFINITE CORE control center")
async def help_command(interaction: discord.Interaction):
    embed = discord.Embed(
        title="INFINITE CORE | Control Center",
        description="Premium VPS deployment and infrastructure management.",
        color=discord.Color.from_rgb(105, 75, 190)
    )
    embed.add_field(name="Virtual Machines", value="`/create-vm` `/my-vms` `/vm-info` `/vm-power` `/vm-delete`", inline=False)
    embed.add_field(name="OS & Resources", value="`/os-list` `/vm-usage` `/vm-password`", inline=False)
    embed.add_field(name="Infrastructure", value="`/system-info` `/firewall-status` `/network-info` `/storage-info`", inline=False)
    embed.add_field(name="Advanced Terminal", value="`/console-access` (disabled by default; allowlist required)", inline=False)
    embed.add_field(name="Administration", value="`/admin-add` `/admin-remove` `/admin-list` `/setup`", inline=False)
    embed.set_footer(text="INFINITE CORE • VPS Management")
    await interaction.response.send_message(embed=embed, ephemeral=True)

@bot.tree.command(name="setup", description="Set the bot's administrator role")
@app_commands.describe(role="Role allowed to administer this bot")
async def setup(interaction: discord.Interaction, role: discord.Role):
    if interaction.user.id != OWNER_ID:
        return await interaction.response.send_message("Only the configured bot owner can run setup.", ephemeral=True)
    from db import set_setting
    await set_setting("admin_role_id", str(role.id))
    await interaction.response.send_message(f"Administrator role set to {role.mention}.", ephemeral=True)

@bot.tree.command(name="admin-add", description="Grant bot administrator access to a user")
@app_commands.describe(user="User to grant administrator access")
async def admin_add(interaction: discord.Interaction, user: discord.Member):
    if interaction.user.id != OWNER_ID:
        return await interaction.response.send_message("Only the bot owner can add administrators.", ephemeral=True)
    from db import add_admin
    await add_admin(user.id, interaction.user.id)
    await interaction.response.send_message(f"Administrator access granted to {user.mention}.", ephemeral=True)

@bot.tree.command(name="admin-remove", description="Remove bot administrator access")
@app_commands.describe(user="User to remove from bot administrators")
async def admin_remove(interaction: discord.Interaction, user: discord.Member):
    if interaction.user.id != OWNER_ID:
        return await interaction.response.send_message("Only the bot owner can remove administrators.", ephemeral=True)
    from db import remove_admin
    await remove_admin(user.id)
    await interaction.response.send_message(f"Administrator access removed from {user.mention}.", ephemeral=True)

@bot.tree.command(name="admin-list", description="Show bot administrators")
async def admin_list(interaction: discord.Interaction):
    if not await admin_check(interaction):
        return
    from db import list_admins
    ids = await list_admins()
    text = "\n".join(f"<@{uid}> (`{uid}`)" for uid in ids) or "No additional admins configured."
    await interaction.response.send_message(embed=discord.Embed(title="Bot Administrators", description=text, color=discord.Color.blurple()), ephemeral=True)

@bot.tree.command(name="system-info", description="Show host system information")
async def system_info(interaction: discord.Interaction):
    if not await admin_check(interaction):
        return
    import psutil, platform, shutil
    embed = discord.Embed(title="Host System", color=discord.Color.blurple())
    embed.add_field(name="OS", value=f"{platform.system()} {platform.release()}", inline=False)
    embed.add_field(name="CPU", value=f"{psutil.cpu_percent(interval=0.2)}% usage • {psutil.cpu_count()} cores")
    mem = psutil.virtual_memory()
    embed.add_field(name="RAM", value=f"{mem.percent}% used • {mem.used//(1024**3)} / {mem.total//(1024**3)} GiB")
    disk = shutil.disk_usage("/")
    embed.add_field(name="Disk", value=f"{disk.used//(1024**3)} / {disk.total//(1024**3)} GiB")
    await interaction.response.send_message(embed=embed, ephemeral=True)

@bot.tree.command(name="os-list", description="Show supported OS image guidance")
async def os_list(interaction: discord.Interaction):
    embed = discord.Embed(title="Available OS images", description="KVM: use an ISO or cloud image already installed on the host. LXC: use an available LXC template. Docker: use a Docker image such as ubuntu:24.04 or debian:12.\n\nThis starter build does not download arbitrary images automatically.", color=discord.Color.blurple())
    await interaction.response.send_message(embed=embed, ephemeral=True)

@bot.tree.command(name="create-vm", description="Create a KVM VM, LXC container, or Docker container")
@app_commands.choices(kind=[
    app_commands.Choice(name="KVM Virtual Machine", value="kvm"),
    app_commands.Choice(name="LXC Container", value="lxc"),
    app_commands.Choice(name="Docker Container", value="docker"),
])
@app_commands.describe(kind="Virtualization type", name="Unique VM/container name", image="Existing image/template/ISO path or Docker image", cpu="CPU cores", memory_mb="Memory in MB", disk_gb="Disk size in GB")
async def create_vm(interaction: discord.Interaction, kind: app_commands.Choice[str], name: str, image: str, cpu: app_commands.Range[int, 1, 64], memory_mb: app_commands.Range[int, 256, 262144], disk_gb: app_commands.Range[int, 1, 2048], owner: discord.Member):
    if not await admin_check(interaction):
        return
    await interaction.response.defer(ephemeral=True, thinking=True)
    from adapters import create_resource
    try:
        result = await create_resource(kind.value, name, image, cpu, memory_mb, disk_gb, owner.id)
        embed = discord.Embed(title="Resource created", description=f"**Type:** {kind.value.upper()}\n**Name:** `{name}`\n**Resource ID:** `{result}`", color=discord.Color.green())
        await interaction.followup.send(embed=embed, ephemeral=True)
        member = owner
        try:
            await member.send(embed=discord.Embed(title="INFINITE CORE • Resource created", description=f"Your requested resource `{name}` was created.\nType: {kind.value.upper()}\nID: `{result}`", color=discord.Color.green()))
        except discord.Forbidden:
            pass
    except Exception as exc:
        await interaction.followup.send(f"Creation failed: `{str(exc)[:1500]}`", ephemeral=True)

@bot.tree.command(name="my-vms", description="List resources created through this bot")
async def my_vms(interaction: discord.Interaction):
    from db import list_resources
    rows = await list_resources(interaction.user.id)
    desc = "\n".join(f"**{r[1]}** • {r[2]} • ID `{r[3]}`" for r in rows) or "No resources recorded for you."
    await interaction.response.send_message(embed=discord.Embed(title="Your Resources", description=desc, color=discord.Color.blurple()), ephemeral=True)

@bot.tree.command(name="vm-power", description="Start, stop, or restart a resource")
@app_commands.choices(action=[app_commands.Choice(name="Start", value="start"), app_commands.Choice(name="Stop", value="stop"), app_commands.Choice(name="Restart", value="restart")])
@app_commands.describe(kind="Resource type", resource_id="VM/container ID", action="Power action")
@app_commands.choices(kind=[app_commands.Choice(name="KVM", value="kvm"), app_commands.Choice(name="LXC", value="lxc"), app_commands.Choice(name="Docker", value="docker")])
async def vm_power(interaction: discord.Interaction, kind: app_commands.Choice[str], resource_id: str, action: app_commands.Choice[str]):
    if not await admin_check(interaction):
        return
    await interaction.response.defer(ephemeral=True)
    from adapters import power_resource
    try:
        output = await power_resource(kind.value, resource_id, action.value)
        await interaction.followup.send(f"**{action.name}** completed.\n```{output[:1500]}```", ephemeral=True)
    except Exception as exc:
        await interaction.followup.send(f"Operation failed: `{str(exc)[:1200]}`", ephemeral=True)

@bot.tree.command(name="vm-delete", description="Delete a resource (confirmation required)")
@app_commands.describe(kind="Resource type", resource_id="VM/container ID", confirm="Set true to confirm deletion")
@app_commands.choices(kind=[app_commands.Choice(name="KVM", value="kvm"), app_commands.Choice(name="LXC", value="lxc"), app_commands.Choice(name="Docker", value="docker")])
async def vm_delete(interaction: discord.Interaction, kind: app_commands.Choice[str], resource_id: str, confirm: bool):
    if not await admin_check(interaction):
        return
    if not confirm:
        return await interaction.response.send_message("Deletion cancelled. Set confirm=true only when you intend to permanently delete this resource.", ephemeral=True)
    await interaction.response.defer(ephemeral=True)
    from adapters import delete_resource
    try:
        out = await delete_resource(kind.value, resource_id)
        await interaction.followup.send(f"Resource deleted.\n```{out[:1000]}```", ephemeral=True)
    except Exception as exc:
        await interaction.followup.send(f"Delete failed: `{str(exc)[:1200]}`", ephemeral=True)

@bot.tree.command(name="vm-usage", description="Show host resource usage")
async def vm_usage(interaction: discord.Interaction):
    import psutil
    m = psutil.virtual_memory()
    await interaction.response.send_message(f"CPU: **{psutil.cpu_percent()}%**\nRAM: **{m.percent}%** ({m.used//(1024**2)} / {m.total//(1024**2)} MB)", ephemeral=True)

@bot.tree.command(name="network-info", description="Show network interface information")
async def network_info(interaction: discord.Interaction):
    if not await admin_check(interaction):
        return
    import psutil
    lines = [f"`{name}`: " + ", ".join(f"{a.address}" for a in addrs if a.family.name in ("AF_INET", "AF_INET6")) for name, addrs in psutil.net_if_addrs().items()]
    await interaction.response.send_message("\n".join(lines)[:1900] or "No interfaces found.", ephemeral=True)

@bot.tree.command(name="storage-info", description="Show host storage usage")
async def storage_info(interaction: discord.Interaction):
    if not await admin_check(interaction):
        return
    import shutil
    d = shutil.disk_usage("/")
    await interaction.response.send_message(f"Root storage: **{d.used//(1024**3)} / {d.total//(1024**3)} GiB** ({d.used/d.total*100:.1f}% used)", ephemeral=True)

@bot.tree.command(name="firewall-status", description="Show UFW firewall status")
async def firewall_status(interaction: discord.Interaction):
    if not await admin_check(interaction):
        return
    import asyncio
    p = await asyncio.create_subprocess_exec("ufw", "status", stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
    out, _ = await p.communicate()
    await interaction.response.send_message(f"```{out.decode(errors='replace')[:1800]}```", ephemeral=True)

@bot.tree.command(name="console-access", description="Request access to the restricted host terminal")
async def console_access(interaction: discord.Interaction):
    if os.getenv("ENABLE_TERMINAL", "false").lower() != "true":
        return await interaction.response.send_message("Terminal is disabled by server configuration. Enable only after reviewing the security guide.", ephemeral=True)
    allowed = {int(x) for x in os.getenv("TERMINAL_ALLOWED_USER_IDS", "").split(",") if x.strip().isdigit()}
    if interaction.user.id not in allowed and interaction.user.id != OWNER_ID:
        return await interaction.response.send_message("You are not allowlisted for terminal access.", ephemeral=True)
    view = discord.ui.View(timeout=60)
    async def yes_cb(i):
        await i.response.send_message("Terminal access request accepted. This starter release intentionally does not expose an unrestricted shell over Discord. Use SSH or deploy a separately hardened command runner.", ephemeral=True)
    async def no_cb(i):
        await i.response.send_message("Terminal session cancelled.", ephemeral=True)
    yes = discord.ui.Button(label="YES", style=discord.ButtonStyle.success)
    no = discord.ui.Button(label="NO", style=discord.ButtonStyle.secondary)
    yes.callback = yes_cb
    no.callback = no_cb
    view.add_item(yes); view.add_item(no)
    await interaction.response.send_message("**Bot Terminal**\nDo you want to request terminal access?", view=view, ephemeral=True)

if __name__ == "__main__":
    if not TOKEN or "PASTE_" in TOKEN:
        raise SystemExit("Set DISCORD_TOKEN in .env before starting.")
    if not OWNER_ID:
        raise SystemExit("Set BOT_OWNER_ID in .env before starting.")
    bot.run(TOKEN)
