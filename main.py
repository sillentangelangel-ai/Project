import asyncio
import json
import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Dict, Optional

import cairosvg
import discord
from discord.ext import commands

CONFIG_FILE = "voice_config.json"

# أكواد الـ SVG التسعة من Lucide بلون رمادي متناسق مع واجهة ديسكورد
SVG_ICONS: Dict[str, str] = {
    "tv_lock": '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 24 24" fill="none" stroke="#949BA4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="16" r="1"/><rect x="3" y="10" width="18" height="12" rx="2"/><path d="M7 10V7a5 5 0 0 1 10 0v3"/></svg>',
    "tv_open": '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 24 24" fill="none" stroke="#949BA4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="16" r="1"/><rect width="18" height="12" x="3" y="10" rx="2"/><path d="M7 10V7a5 5 0 0 1 9.33-2.5"/></svg>',
    "tv_hide": '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 24 24" fill="none" stroke="#949BA4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10.733 5.076a10.744 10.744 0 0 1 11.205 6.575 1 1 0 0 1 0 .696 10.8 10.8 0 0 1-1.444 2.49"/><path d="M14.084 14.158a3 3 0 0 1-4.242-4.242"/><path d="M17.479 17.499a10.75 10.75 0 0 1-15.417-5.151 1 1 0 0 1 0-.696 10.75 10.75 0 0 1 4.446-5.143"/><path d="m2 2 20 20"/></svg>',
    "tv_show": '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 24 24" fill="none" stroke="#949BA4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2.062 12.348a1 1 0 0 1 0-.696 10.75 10.75 0 0 1 19.876 0 1 1 0 0 1 0 .696 10.75 10.75 0 0 1-19.876 0"/><circle cx="12" cy="12" r="3"/></svg>',
    "tv_rename": '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 24 24" fill="none" stroke="#949BA4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.375 2.625a1 1 0 0 1 3 3l-9.013 9.014a2 2 0 0 1-.853.505l-2.873.84a.5.5 0 0 1-.62-.62l.84-2.873a2 2 0 0 1 .506-.852z"/></svg>',
    "tv_limit": '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 24 24" fill="none" stroke="#949BA4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 21a8 8 0 0 1 13.292-6"/><circle cx="10" cy="8" r="5"/><path d="M19 16v6"/><path d="M22 19h-6"/></svg>',
    "tv_region": '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 24 24" fill="none" stroke="#949BA4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15.929 10.563A14.5 14.5 0 0 1 12 22a1 1 0 0 1 0-20 15 15 0 0 1 .68.768"/><path d="M19 2v6"/><path d="M21.92 10.734A10 10 0 0 1 12 22a14.5 14.5 0 0 1 0-20 10 10 0 0 1 1.266.08"/><path d="M22 12H2"/><path d="M22 5h-6"/></svg>',
    "tv_ptt": '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 24 24" fill="none" stroke="#949BA4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 17v4"/><path d="M18 11a6 6 0 0 0-3-5.197"/><path d="M2 11a10 10 0 0 1 5-8.662"/><path d="M22 11a10 10 0 0 0-5-8.662"/><path d="M6 11a6 6 0 0 1 3-5.197"/><path d="M9 21h6"/><rect x="10" y="9" width="4" height="8" rx="2"/></svg>',
    "tv_music": '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 24 24" fill="none" stroke="#949BA4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 16V3a1 1 0 0 0-1.28-.96l-10 2.917a1 1 0 0 0-.72.96V19"/><circle cx="18" cy="16" r="3"/><circle cx="6" cy="19" r="3"/></svg>',
}

DEFAULT_CONFIG = {
    "hub_channel_id": 0,
    "category_id": 0,
    "temp_name_format": "🔊 {user}",
    "emojis": {},
}


# --- خادم HTTP خفيف لمنفذ Render Web Service ---
class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")

    def log_message(self, format, *args):
        return


def start_health_server():
    port = int(os.getenv("PORT", "10000"))
    server = HTTPServer(("0.0.0.0", port), HealthHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()


def load_config() -> dict:
    if not os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(DEFAULT_CONFIG, f, indent=2)
        return json.loads(json.dumps(DEFAULT_CONFIG))
    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_config(cfg: dict):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)


# --- النوافذ المنبثقة (Modals) ---
class RenameModal(discord.ui.Modal, title="Rename Room"):
    new_name = discord.ui.TextInput(
        label="New Room Name",
        placeholder="Enter a new name for your voice room...",
        min_length=1,
        max_length=80,
    )

    def __init__(self, channel: discord.VoiceChannel):
        super().__init__()
        self.channel = channel
        self.new_name.default = channel.name

    async def on_submit(self, interaction: discord.Interaction):
        await self.channel.edit(name=self.new_name.value.strip())
        await interaction.response.send_message(
            f"✅ Room renamed to **{self.new_name.value.strip()}**.", ephemeral=True
        )


class LimitModal(discord.ui.Modal, title="Change Limit"):
    limit_input = discord.ui.TextInput(
        label="Member Limit (0 for unlimited, 1-99)",
        placeholder="0",
        min_length=1,
        max_length=2,
    )

    def __init__(self, channel: discord.VoiceChannel):
        super().__init__()
        self.channel = channel
        self.limit_input.default = str(channel.user_limit)

    async def on_submit(self, interaction: discord.Interaction):
        raw = self.limit_input.value.strip()
        if not raw.isdigit() or not (0 <= int(raw) <= 99):
            await interaction.response.send_message(
                "❌ Please enter a valid number between 0 and 99.", ephemeral=True
            )
            return
        limit = int(raw)
        await self.channel.edit(user_limit=limit)
        msg = "unlimited" if limit == 0 else str(limit)
        await interaction.response.send_message(
            f"✅ Member limit set to **{msg}**.", ephemeral=True
        )


# --- قائمة اختيار السيرفر الصوتي (Region) ---
class RegionSelect(discord.ui.Select):
    def __init__(self, channel: discord.VoiceChannel):
        self.channel = channel
        options = [
            discord.SelectOption(label="Automatic", value="auto", description="Best server automatically"),
            discord.SelectOption(label="Rotterdam (Europe)", value="rotterdam"),
            discord.SelectOption(label="Frankfurt (Europe)", value="frankfurt"),
            discord.SelectOption(label="Dubai (Middle East)", value="dubai"),
            discord.SelectOption(label="Singapore (Asia)", value="singapore"),
            discord.SelectOption(label="US East", value="us-east"),
        ]
        super().__init__(placeholder="Select a voice region...", options=options)

    async def callback(self, interaction: discord.Interaction):
        val = None if self.values[0] == "auto" else self.values[0]
        await self.channel.edit(rtc_region=val)
        await interaction.response.edit_message(
            content=f"✅ Voice region changed to **{self.values[0]}**.", view=None
        )


class RegionView(discord.ui.View):
    def __init__(self, channel: discord.VoiceChannel):
        super().__init__(timeout=60)
        self.add_item(RegionSelect(channel))


# --- القائمة المنسدلة الرئيسية ---
class RoomControlSelect(discord.ui.Select):
    def __init__(self, bot: "TempVoiceBot"):
        self.bot = bot
        em = bot.emoji_objects

        options = [
            discord.SelectOption(
                label="Lock",
                value="lock",
                description="Prevent new members from joining",
                emoji=em.get("tv_lock"),
            ),
            discord.SelectOption(
                label="Open",
                value="open",
                description="Allow everyone to join",
                emoji=em.get("tv_open"),
            ),
            discord.SelectOption(
                label="Hide",
                value="hide",
                description="Hide the room from other members",
                emoji=em.get("tv_hide"),
            ),
            discord.SelectOption(
                label="Show",
                value="show",
                description="Show the room to other members",
                emoji=em.get("tv_show"),
            ),
            discord.SelectOption(
                label="Rename Room",
                value="rename",
                description="Change the room name",
                emoji=em.get("tv_rename"),
            ),
            discord.SelectOption(
                label="Change Limit",
                value="limit",
                description="Set the member limit",
                emoji=em.get("tv_limit"),
            ),
            discord.SelectOption(
                label="Change Region",
                value="region",
                description="Change the voice region",
                emoji=em.get("tv_region"),
            ),
            discord.SelectOption(
                label="Push To Talk",
                value="ptt",
                description="Turn push to talk on or off for the room",
                emoji=em.get("tv_ptt"),
            ),
            discord.SelectOption(
                label="Music Bot",
                value="music",
                description="Move the music bot to your room",
                emoji=em.get("tv_music"),
            ),
        ]

        super().__init__(
            placeholder="Change the look of your room",
            min_values=1,
            max_values=1,
            options=options,
            custom_id="temp_voice_main_select",
        )

    async def callback(self, interaction: discord.Interaction):
        member = interaction.user
        if not isinstance(member, discord.Member) or not member.voice or not member.voice.channel:
            await interaction.response.send_message(
                "❌ You must be inside your temporary voice room first.", ephemeral=True
            )
            return

        channel = member.voice.channel
        if not isinstance(channel, discord.VoiceChannel):
            return

        owner_id = self.bot.temp_owners.get(channel.id)
        if owner_id is None:
            await interaction.response.send_message(
                "❌ This is not a managed temporary voice room.", ephemeral=True
            )
            return

        if owner_id != member.id:
            await interaction.response.send_message(
                "❌ Only the room owner can use these controls.", ephemeral=True
            )
            return

        choice = self.values[0]
        guild = interaction.guild
        assert guild is not None

        if choice == "lock":
            await channel.set_permissions(guild.default_role, connect=False)
            await interaction.response.send_message("🔒 Room is now **locked**.", ephemeral=True)

        elif choice == "open":
            await channel.set_permissions(guild.default_role, connect=True)
            await interaction.response.send_message("🔓 Room is now **open**.", ephemeral=True)

        elif choice == "hide":
            await channel.set_permissions(guild.default_role, view_channel=False)
            await interaction.response.send_message("🙈 Room is now **hidden**.", ephemeral=True)

        elif choice == "show":
            await channel.set_permissions(guild.default_role, view_channel=True)
            await interaction.response.send_message("👁️ Room is now **visible**.", ephemeral=True)

        elif choice == "rename":
            await interaction.response.send_modal(RenameModal(channel))

        elif choice == "limit":
            await interaction.response.send_modal(LimitModal(channel))

        elif choice == "region":
            await interaction.response.send_message(
                "Choose a voice region:", view=RegionView(channel), ephemeral=True
            )

        elif choice == "ptt":
            current = channel.overwrites_for(guild.default_role).use_voice_activation
            new_vad = False if (current is None or current is True) else True
            await channel.set_permissions(guild.default_role, use_voice_activation=new_vad)
            state = "ON (Forced)" if not new_vad else "OFF (Voice Activity Allowed)"
            await interaction.response.send_message(
                f"🎙️ Push To Talk mode is now **{state}**.", ephemeral=True
            )

        elif choice == "music":
            moved = False
            for m in guild.members:
                if m.bot and self.bot.user and m.id != self.bot.user.id:
                    if m.voice and m.voice.channel and len(m.voice.channel.members) == 1:
                        try:
                            await m.move_to(channel)
                            await interaction.response.send_message(
                                f"🎵 Moved **{m.display_name}** to your room.", ephemeral=True
                            )
                            moved = True
                            break
                        except discord.Forbidden:
                            pass
            if not moved:
                await interaction.response.send_message(
                    "❌ No idle music bot found in voice channels to move.", ephemeral=True
                )


class TempVoicePanelView(discord.ui.View):
    def __init__(self, bot: "TempVoiceBot"):
        super().__init__(timeout=None)
        self.add_item(RoomControlSelect(bot))


class TempVoiceBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.guilds = True
        intents.members = True
        intents.voice_states = True
        intents.message_content = True
        super().__init__(command_prefix="-", intents=intents)
        self.config = load_config()
        self.temp_owners: Dict[int, int] = {}
        self.emoji_objects: Dict[str, discord.Emoji] = {}

    async def sync_application_emojis(self):
        """يرفع أيقونات الـ SVG تلقائياً كـ Application Emojis على البوت."""
        try:
            existing = await self.fetch_application_emojis()
        except Exception as exc:
            print(f"⚠️ Could not fetch application emojis: {exc}")
            return

        by_name = {e.name: e for e in existing}

        for name, svg_code in SVG_ICONS.items():
            if name in by_name:
                self.emoji_objects[name] = by_name[name]
                self.config["emojis"][name] = str(by_name[name])
                continue

            try:
                png_bytes = cairosvg.svg2png(bytestring=svg_code.encode("utf-8"))
                created = await self.create_application_emoji(name=name, image=png_bytes)
                self.emoji_objects[name] = created
                self.config["emojis"][name] = str(created)
                await asyncio.sleep(0.5)
            except Exception as exc:
                print(f"⚠️ Failed to sync emoji '{name}': {exc}")

        save_config(self.config)
        print("✅ Application emoji sync finished.")

    async def setup_hook(self):
        await self.sync_application_emojis()
        self.add_view(TempVoicePanelView(self))
        await self.tree.sync()

    async def on_ready(self):
        print(f"Logged in as {self.user} (ID: {self.user.id})")


bot = TempVoiceBot()


@bot.tree.command(name="setup_voice", description="Setup Temporary Voice Hub and Control Panel")
@discord.app_commands.default_permissions(administrator=True)
async def setup_voice(
    interaction: discord.Interaction,
    hub_channel: discord.VoiceChannel,
    category: Optional[discord.CategoryChannel] = None,
):
    bot.config["hub_channel_id"] = hub_channel.id
    bot.config["category_id"] = category.id if category else 0
    save_config(bot.config)

    embed = discord.Embed(
        title="Temporary Voice Control Panel",
        description=(
            f"Join {hub_channel.mention} to create your own private voice channel.\n"
            "Use the dropdown menu below to customize and manage your room."
        ),
        color=0x2B2D31,
    )
    await interaction.response.send_message(embed=embed, view=TempVoicePanelView(bot))


@bot.event
async def on_voice_state_update(
    member: discord.Member,
    before: discord.VoiceState,
    after: discord.VoiceState,
):
    hub_id = int(bot.config.get("hub_channel_id", 0))

    if after.channel and after.channel.id == hub_id:
        guild = member.guild
        cat_id = int(bot.config.get("category_id", 0))
        category = guild.get_channel(cat_id) if cat_id else after.channel.category
        if category is not None and not isinstance(category, discord.CategoryChannel):
            category = after.channel.category

        name_fmt = bot.config.get("temp_name_format", "🔊 {user}")
        temp_channel = await guild.create_voice_channel(
            name=name_fmt.format(user=member.display_name),
            category=category,
        )
        await temp_channel.set_permissions(member, connect=True, view_channel=True, manage_channels=True)
        bot.temp_owners[temp_channel.id] = member.id
        await member.move_to(temp_channel)

    if before.channel and before.channel.id in bot.temp_owners:
        if len(before.channel.members) == 0:
            bot.temp_owners.pop(before.channel.id, None)
            try:
                await before.channel.delete(reason="Temporary voice channel empty")
            except discord.NotFound:
                pass


def main():
    token = os.getenv("DISCORD_TOKEN", "").strip()
    if not token:
        raise RuntimeError("Missing DISCORD_TOKEN environment variable")
    start_health_server()
    bot.run(token)


if __name__ == "__main__":
    main()
