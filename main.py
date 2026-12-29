import asyncio
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Dict, Optional, Set

import aiohttp
import cairosvg
import discord
from discord.ext import commands

CONFIG_FILE = "voice_config.json"

# جميع أيقونات Lucide الـ 23 بلون رمادي متناسق
SVG_ICONS: Dict[str, str] = {
    # 1. قائمة مظهر الروم (9)
    "tv_lock": '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 24 24" fill="none" stroke="#949BA4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="16" r="1"/><rect x="3" y="10" width="18" height="12" rx="2"/><path d="M7 10V7a5 5 0 0 1 10 0v3"/></svg>',
    "tv_open": '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 24 24" fill="none" stroke="#949BA4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="16" r="1"/><rect width="18" height="12" x="3" y="10" rx="2"/><path d="M7 10V7a5 5 0 0 1 9.33-2.5"/></svg>',
    "tv_hide": '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 24 24" fill="none" stroke="#949BA4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10.733 5.076a10.744 10.744 0 0 1 11.205 6.575 1 1 0 0 1 0 .696 10.8 10.8 0 0 1-1.444 2.49"/><path d="M14.084 14.158a3 3 0 0 1-4.242-4.242"/><path d="M17.479 17.499a10.75 10.75 0 0 1-15.417-5.151 1 1 0 0 1 0-.696 10.75 10.75 0 0 1 4.446-5.143"/><path d="m2 2 20 20"/></svg>',
    "tv_show": '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 24 24" fill="none" stroke="#949BA4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2.062 12.348a1 1 0 0 1 0-.696 10.75 10.75 0 0 1 19.876 0 1 1 0 0 1 0 .696 10.75 10.75 0 0 1-19.876 0"/><circle cx="12" cy="12" r="3"/></svg>',
    "tv_rename": '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 24 24" fill="none" stroke="#949BA4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.375 2.625a1 1 0 0 1 3 3l-9.013 9.014a2 2 0 0 1-.853.505l-2.873.84a.5.5 0 0 1-.62-.62l.84-2.873a2 2 0 0 1 .506-.852z"/></svg>',
    "tv_limit": '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 24 24" fill="none" stroke="#949BA4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 21a8 8 0 0 1 13.292-6"/><circle cx="10" cy="8" r="5"/><path d="M19 16v6"/><path d="M22 19h-6"/></svg>',
    "tv_region": '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 24 24" fill="none" stroke="#949BA4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15.929 10.563A14.5 14.5 0 0 1 12 22a1 1 0 0 1 0-20 15 15 0 0 1 .68.768"/><path d="M19 2v6"/><path d="M21.92 10.734A10 10 0 0 1 12 22a14.5 14.5 0 0 1 0-20 10 10 0 0 1 1.266.08"/><path d="M22 12H2"/><path d="M22 5h-6"/></svg>',
    "tv_ptt": '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 24 24" fill="none" stroke="#949BA4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 17v4"/><path d="M18 11a6 6 0 0 0-3-5.197"/><path d="M2 11a10 10 0 0 1 5-8.662"/><path d="M22 11a10 10 0 0 0-5-8.662"/><path d="M6 11a6 6 0 0 1 3-5.197"/><path d="M9 21h6"/><rect x="10" y="9" width="4" height="8" rx="2"/></svg>',
    "tv_music": '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 24 24" fill="none" stroke="#949BA4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 16V3a1 1 0 0 0-1.28-.96l-10 2.917a1 1 0 0 0-.72.96V19"/><circle cx="18" cy="16" r="3"/><circle cx="6" cy="19" r="3"/></svg>',

    # 2. قائمة الوصول والأعضاء (8)
    "tv_trust": '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 24 24" fill="none" stroke="#949BA4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 21a8 8 0 0 1 8-8 5 5 0 1 1 4.845-3.759"/><path d="M22 17.5c0 2.5-1.75 3.75-3.83 4.474a.5.5 0 0 1-.335-.005C15.75 21.25 14 20 14 17.5V14a.5.5 0 0 1 .5-.499c1 0 2.25-.6 3.12-1.36a.6.6 0 0 1 .76-.001c.875.765 2.12 1.36 3.12 1.36a.5.5 0 0 1 .5.5z"/></svg>',
    "tv_untrust": '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 24 24" fill="none" stroke="#949BA4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><line x1="22" x2="16" y1="11" y2="11"/></svg>',
    "tv_trusted_list": '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 24 24" fill="none" stroke="#949BA4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 21a8 8 0 0 0-16 0"/><circle cx="10" cy="8" r="5"/><path d="M22 20c0-3.37-2-6.5-4-8a5 5 0 0 0-.45-8.3"/></svg>',
    "tv_block": '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 24 24" fill="none" stroke="#949BA4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M19 16v-2a2 2 0 0 0-4 0v2"/><path d="M9.5 15H7a4 4 0 0 0-4 4v2"/><circle cx="10" cy="7" r="4"/><rect x="13" y="16" width="8" height="5" rx=".899"/></svg>',
    "tv_unblock": '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 24 24" fill="none" stroke="#949BA4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 11v6"/><path d="M20 13h2"/><path d="M3 21v-2a4 4 0 0 1 4-4h6a4 4 0 0 1 2.072.578"/><circle cx="10" cy="7" r="4"/><circle cx="20" cy="19" r="2"/></svg>',
    "tv_kick": '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 24 24" fill="none" stroke="#949BA4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M19.99 13v4"/><path d="M19.99 21H20"/><path d="M4 21a8 8 0 0 1 11.99-6.934"/><circle cx="12" cy="8" r="5"/></svg>',
    "tv_transfer": '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 24 24" fill="none" stroke="#949BA4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="M6.376 18.91a6 6 0 0 1 11.249.003"/><circle cx="12" cy="11" r="4"/></svg>',
    "tv_blocked_list": '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 24 24" fill="none" stroke="#949BA4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M16 5H3"/><path d="M16 12H3"/><path d="M16 19H3"/><path d="M21 5h.01"/><path d="M21 12h.01"/><path d="M21 19h.01"/></svg>',

    # 3. قائمة إدارة الشات (5)
    "tv_chat_mute": '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 24 24" fill="none" stroke="#949BA4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m2 2 20 20"/><path d="M4.93 4.929a10 10 0 0 0-1.938 11.412 2 2 0 0 1 .094 1.167l-1.065 3.29a1 1 0 0 0 1.236 1.168l3.413-.998a2 2 0 0 1 1.099.092 10 10 0 0 0 11.302-1.989"/><path d="M8.35 2.69A10 10 0 0 1 21.3 15.65"/></svg>',
    "tv_chat_unmute": '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 24 24" fill="none" stroke="#949BA4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3.086 17.509a2 2 0 0 0-.094-1.167 10 10 0 1 1 4.777 4.719 2 2 0 0 0-1.099-.092l-3.413.998a1 1 0 0 1-1.236-1.168z"/><path d="M8 12h9"/><path d="M8 16h5"/><path d="M8 8h7"/></svg>',
    "tv_chat_open": '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 24 24" fill="none" stroke="#949BA4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 17a2 2 0 0 1-2 2H6.828a2 2 0 0 0-1.414.586l-2.202 2.202A.71.71 0 0 1 2 21.286V5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2z"/><path d="M12 11h.01"/><path d="M16 11h.01"/><path d="M8 11h.01"/></svg>',
    "tv_chat_lock": '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 24 24" fill="none" stroke="#949BA4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 17a2 2 0 0 1-2 2H6.828a2 2 0 0 0-1.414.586l-2.202 2.202A.71.71 0 0 1 2 21.286V5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2z"/><path d="m14.5 8.5-5 5"/><path d="m9.5 8.5 5 5"/></svg>',
    "tv_chat_clear": '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 24 24" fill="none" stroke="#949BA4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 17a2 2 0 0 1-2 2H6.828a2 2 0 0 0-1.414.586l-2.202 2.202A.71.71 0 0 1 2 21.286V5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2z"/><path d="M7 11h10"/><path d="M7 15h6"/><path d="M7 7h8"/></svg>',

    # 4. أيقونة حذف الروم للوق (1)
    "tv_trash": '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 24 24" fill="none" stroke="#949BA4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 11v6"/><path d="M14 11v6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6"/><path d="M3 6h18"/><path d="M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>',
}

CDN_ICONS: Dict[str, str] = {
    "tv_room": "https://cdn.discordapp.com/emojis/1583104199980355805.webp?size=96",
    "tv_crown": "https://cdn.discordapp.com/emojis/1583104197794996305.webp?size=96",
}

DEFAULT_CONFIG = {
    "hub_channel_id": 0,
    "category_id": 0,
    "report_channel_id": 0,
    "log_create_channel_id": 0,
    "log_delete_channel_id": 0,
    "temp_name_format": "{user}'s Room",
    "emojis": {},
}


# --- خادم HTTP لمنفذ Render Web Service ---
class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")

    def do_HEAD(self):
        self.send_response(200)
        self.end_headers()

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
        data = json.load(f)
    merged = json.loads(json.dumps(DEFAULT_CONFIG))
    merged.update(data)
    return merged


def save_config(cfg: dict):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)


# --- بيانات كل روم مؤقت ---
class RoomState:
    def __init__(self, owner_id: int, room_name: str):
        self.owner_id: int = owner_id
        self.room_name: str = room_name
        self.trusted: Set[int] = set()
        self.blocked: Set[int] = set()
        self.chat_locked: bool = False
        self.auto_clear: bool = False

    def can_manage(self, user_id: int) -> bool:
        return user_id == self.owner_id or user_id in self.trusted


# --- النوافذ المنبثقة (Modals) ---
class RenameModal(discord.ui.Modal, title="Rename Room"):
    new_name = discord.ui.TextInput(
        label="New Room Name",
        placeholder="Enter a new room name...",
        min_length=1,
        max_length=80,
    )

    def __init__(self, channel: discord.VoiceChannel, state: RoomState):
        super().__init__()
        self.channel = channel
        self.state = state
        self.new_name.default = channel.name

    async def on_submit(self, interaction: discord.Interaction):
        clean_name = self.new_name.value.strip()
        await self.channel.edit(name=clean_name)
        self.state.room_name = clean_name
        await interaction.response.send_message(
            f"Room renamed to **{clean_name}**.", ephemeral=True
        )


class LimitModal(discord.ui.Modal, title="Change Limit"):
    limit_input = discord.ui.TextInput(
        label="Member Limit (0 = unlimited, 1-99)",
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
                "Enter a valid number between 0 and 99.", ephemeral=True
            )
            return
        limit = int(raw)
        await self.channel.edit(user_limit=limit)
        msg = "unlimited" if limit == 0 else str(limit)
        await interaction.response.send_message(f"Member limit set to **{msg}**.", ephemeral=True)


class ReportModal(discord.ui.Modal, title="Report Vandalism"):
    details = discord.ui.TextInput(
        label="What happened?",
        style=discord.TextStyle.paragraph,
        placeholder="Describe the issue or mention the user causing trouble...",
        min_length=5,
        max_length=500,
    )

    def __init__(self, bot: "TempVoiceBot", channel: discord.VoiceChannel):
        super().__init__()
        self.bot = bot
        self.channel = channel

    async def on_submit(self, interaction: discord.Interaction):
        guild = interaction.guild
        report_id = int(self.bot.config.get("report_channel_id", 0))
        report_ch = guild.get_channel(report_id) if (guild and report_id) else None

        embed = discord.Embed(
            title="Voice Room Vandalism Report",
            color=discord.Color.red(),
        )
        embed.add_field(name="Reporter", value=f"{interaction.user.mention} (`{interaction.user.id}`)", inline=False)
        embed.add_field(name="Room", value=f"{self.channel.mention} (`{self.channel.id}`)", inline=False)
        embed.add_field(name="Details", value=self.details.value.strip(), inline=False)

        if isinstance(report_ch, discord.TextChannel):
            await report_ch.send(embed=embed)

        await interaction.response.send_message(
            "Your report has been submitted to staff.", ephemeral=True
        )


# --- قائمة اختيار السيرفر الصوتي ---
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
            content=f"Voice region changed to **{self.values[0]}**.", view=None
        )


class RegionView(discord.ui.View):
    def __init__(self, channel: discord.VoiceChannel):
        super().__init__(timeout=60)
        self.add_item(RegionSelect(channel))


# --- قائمة اختيار عضو لتنفيذ إجراء عليه ---
class MemberActionSelect(discord.ui.UserSelect):
    def __init__(self, bot: "TempVoiceBot", channel: discord.VoiceChannel, state: RoomState, action: str):
        self.bot = bot
        self.channel = channel
        self.state = state
        self.action = action
        super().__init__(placeholder="Select a member...", min_values=1, max_values=1)

    async def callback(self, interaction: discord.Interaction):
        target = self.values[0]
        guild = interaction.guild
        if not guild:
            return
        member = guild.get_member(target.id)
        if not member:
            await interaction.response.edit_message(content="Member not found in server.", view=None)
            return

        if member.id == self.state.owner_id and self.action != "transfer":
            await interaction.response.edit_message(content="You cannot apply this action to the room owner.", view=None)
            return

        if self.action == "trust":
            self.state.trusted.add(member.id)
            await self.channel.set_permissions(member, connect=True, view_channel=True, send_messages=True)
            await interaction.response.edit_message(content=f"**{member.display_name}** is now trusted.", view=None)

        elif self.action == "untrust":
            self.state.trusted.discard(member.id)
            await self.channel.set_permissions(member, overwrite=None)
            await interaction.response.edit_message(content=f"Removed trust from **{member.display_name}**.", view=None)

        elif self.action == "block":
            self.state.blocked.add(member.id)
            self.state.trusted.discard(member.id)
            await self.channel.set_permissions(member, connect=False, view_channel=False)
            if member.voice and member.voice.channel == self.channel:
                try:
                    await member.move_to(None)
                except discord.Forbidden:
                    pass
            await interaction.response.edit_message(content=f"Blocked **{member.display_name}** from your room.", view=None)

        elif self.action == "unblock":
            self.state.blocked.discard(member.id)
            await self.channel.set_permissions(member, overwrite=None)
            await interaction.response.edit_message(content=f"Unblocked **{member.display_name}**.", view=None)

        elif self.action == "kick":
            if member.voice and member.voice.channel == self.channel:
                try:
                    await member.move_to(None)
                    await interaction.response.edit_message(content=f"Disconnected **{member.display_name}**.", view=None)
                except discord.Forbidden:
                    await interaction.response.edit_message(content="Missing permission to disconnect member.", view=None)
            else:
                await interaction.response.edit_message(content="That member is not in your room.", view=None)

        elif self.action == "transfer":
            if not member.voice or member.voice.channel != self.channel:
                await interaction.response.edit_message(
                    content="Member must be inside the voice room to receive ownership.", view=None
                )
                return
            self.state.owner_id = member.id
            self.state.trusted.discard(member.id)
            await self.channel.set_permissions(member, connect=True, view_channel=True, manage_channels=True)
            await interaction.response.edit_message(
                content=f"Ownership transferred to **{member.display_name}**.", view=None
            )

        elif self.action == "chat_mute":
            await self.channel.set_permissions(member, send_messages=False)
            await interaction.response.edit_message(
                content=f"Muted **{member.display_name}** in room chat.", view=None
            )

        elif self.action == "chat_unmute":
            await self.channel.set_permissions(member, send_messages=True)
            await interaction.response.edit_message(
                content=f"Unmuted **{member.display_name}** in room chat.", view=None
            )


class MemberActionView(discord.ui.View):
    def __init__(self, bot: "TempVoiceBot", channel: discord.VoiceChannel, state: RoomState, action: str):
        super().__init__(timeout=60)
        self.add_item(MemberActionSelect(bot, channel, state, action))


# --- دالة مساعدة للتحقق من ملكية/صلاحية الروم ---
async def validate_room(
    bot: "TempVoiceBot", interaction: discord.Interaction, owner_only: bool = False
) -> Optional[tuple[discord.VoiceChannel, RoomState]]:
    member = interaction.user
    if not isinstance(member, discord.Member) or not member.voice or not member.voice.channel:
        await interaction.response.send_message(
            "Join your temporary voice room first.", ephemeral=True
        )
        return None

    channel = member.voice.channel
    if not isinstance(channel, discord.VoiceChannel):
        return None

    state = bot.rooms.get(channel.id)
    if not state:
        await interaction.response.send_message(
            "This is not a managed temporary voice room.", ephemeral=True
        )
        return None

    if owner_only and member.id != state.owner_id:
        await interaction.response.send_message(
            "Only the room owner can perform this action.", ephemeral=True
        )
        return None

    if not owner_only and not state.can_manage(member.id):
        await interaction.response.send_message(
            "Only the room owner or trusted members can use this.", ephemeral=True
        )
        return None

    return channel, state


# =========================================================
# القوائم الثلاث (Components v2)
# =========================================================
class LookSelect(discord.ui.Select):
    def __init__(self, bot: "TempVoiceBot"):
        self.bot = bot
        em = bot.emoji_objects
        options = [
            discord.SelectOption(label="Lock", value="lock", description="Prevent new members from joining", emoji=em.get("tv_lock")),
            discord.SelectOption(label="Open", value="open", description="Allow everyone to join", emoji=em.get("tv_open")),
            discord.SelectOption(label="Hide", value="hide", description="Hide the room from other members", emoji=em.get("tv_hide")),
            discord.SelectOption(label="Show", value="show", description="Show the room to other members", emoji=em.get("tv_show")),
            discord.SelectOption(label="Rename Room", value="rename", description="Change the room name", emoji=em.get("tv_rename")),
            discord.SelectOption(label="Change Limit", value="limit", description="Set the member limit", emoji=em.get("tv_limit")),
            discord.SelectOption(label="Change Region", value="region", description="Change the voice region", emoji=em.get("tv_region")),
            discord.SelectOption(label="Push To Talk", value="ptt", description="Turn push to talk on or off for the room", emoji=em.get("tv_ptt")),
            discord.SelectOption(label="Music Bot", value="music", description="Move the music bot to your room", emoji=em.get("tv_music")),
        ]
        super().__init__(
            placeholder="Change the look of your room",
            min_values=1,
            max_values=1,
            options=options,
            custom_id="tv_select_look",
        )

    async def callback(self, interaction: discord.Interaction):
        res = await validate_room(self.bot, interaction)
        if not res:
            return
        channel, state = res
        guild = interaction.guild
        assert guild is not None
        choice = self.values[0]

        if choice == "lock":
            await channel.set_permissions(guild.default_role, connect=False)
            await interaction.response.send_message("Room is now **locked**.", ephemeral=True)
        elif choice == "open":
            await channel.set_permissions(guild.default_role, connect=True)
            await interaction.response.send_message("Room is now **open**.", ephemeral=True)
        elif choice == "hide":
            await channel.set_permissions(guild.default_role, view_channel=False)
            await interaction.response.send_message("Room is now **hidden**.", ephemeral=True)
        elif choice == "show":
            await channel.set_permissions(guild.default_role, view_channel=True)
            await interaction.response.send_message("Room is now **visible**.", ephemeral=True)
        elif choice == "rename":
            await interaction.response.send_modal(RenameModal(channel, state))
        elif choice == "limit":
            await interaction.response.send_modal(LimitModal(channel))
        elif choice == "region":
            await interaction.response.send_message("Select a voice region:", view=RegionView(channel), ephemeral=True)
        elif choice == "ptt":
            current = channel.overwrites_for(guild.default_role).use_voice_activation
            new_vad = False if (current is None or current is True) else True
            await channel.set_permissions(guild.default_role, use_voice_activation=new_vad)
            state_txt = "ON (Forced)" if not new_vad else "OFF (Voice Activity Allowed)"
            await interaction.response.send_message(f"Push To Talk is now **{state_txt}**.", ephemeral=True)
        elif choice == "music":
            moved = False
            for m in guild.members:
                if m.bot and self.bot.user and m.id != self.bot.user.id:
                    if m.voice and m.voice.channel and len(m.voice.channel.members) == 1:
                        try:
                            await m.move_to(channel)
                            await interaction.response.send_message(
                                f"Moved **{m.display_name}** to your room.", ephemeral=True
                            )
                            moved = True
                            break
                        except discord.Forbidden:
                            pass
            if not moved:
                await interaction.response.send_message(
                    "No idle music bot found in voice channels.", ephemeral=True
                )


class AccessSelect(discord.ui.Select):
    def __init__(self, bot: "TempVoiceBot"):
        self.bot = bot
        em = bot.emoji_objects
        options = [
            discord.SelectOption(label="Trust Member", value="trust", description="Let a member control your room with you", emoji=em.get("tv_trust")),
            discord.SelectOption(label="Untrust Member", value="untrust", description="Remove a member's control access", emoji=em.get("tv_untrust")),
            discord.SelectOption(label="Trusted Users", value="trusted_list", description="View the members you trust", emoji=em.get("tv_trusted_list")),
            discord.SelectOption(label="Block Member", value="block", description="Stop a member from joining your room", emoji=em.get("tv_block")),
            discord.SelectOption(label="Unblock Member", value="unblock", description="Let a blocked member join again", emoji=em.get("tv_unblock")),
            discord.SelectOption(label="Kick Member", value="kick", description="Disconnect a member from your room", emoji=em.get("tv_kick")),
            discord.SelectOption(label="Transfer Ownership", value="transfer", description="Give the room to a member inside it", emoji=em.get("tv_transfer")),
            discord.SelectOption(label="View Blocked Members", value="blocked_list", description="View the members you blocked", emoji=em.get("tv_blocked_list")),
        ]
        super().__init__(
            placeholder="Change access to your room",
            min_values=1,
            max_values=1,
            options=options,
            custom_id="tv_select_access",
        )

    async def callback(self, interaction: discord.Interaction):
        choice = self.values[0]
        owner_required = choice in {"trust", "untrust", "transfer"}
        res = await validate_room(self.bot, interaction, owner_only=owner_required)
        if not res:
            return
        channel, state = res

        if choice == "trusted_list":
            if not state.trusted:
                await interaction.response.send_message("You have no trusted members.", ephemeral=True)
            else:
                mentions = ", ".join(f"<@{uid}>" for uid in state.trusted)
                await interaction.response.send_message(f"**Trusted Users:** {mentions}", ephemeral=True)
            return

        if choice == "blocked_list":
            if not state.blocked:
                await interaction.response.send_message("You have no blocked members.", ephemeral=True)
            else:
                mentions = ", ".join(f"<@{uid}>" for uid in state.blocked)
                await interaction.response.send_message(f"**Blocked Members:** {mentions}", ephemeral=True)
            return

        await interaction.response.send_message(
            "Choose a member:", view=MemberActionView(self.bot, channel, state, choice), ephemeral=True
        )


class ChatSelect(discord.ui.Select):
    def __init__(self, bot: "TempVoiceBot"):
        self.bot = bot
        em = bot.emoji_objects
        options = [
            discord.SelectOption(label="Unmute in Chat", value="chat_unmute", description="Let a muted member type again", emoji=em.get("tv_chat_unmute")),
            discord.SelectOption(label="Mute in Chat", value="chat_mute", description="Stop a member from typing in the room chat", emoji=em.get("tv_chat_mute")),
            discord.SelectOption(label="Open Chat", value="chat_open", description="Let everyone type in the room chat", emoji=em.get("tv_chat_open")),
            discord.SelectOption(label="Lock Chat", value="chat_lock", description="Only the owner and trusted members can type", emoji=em.get("tv_chat_lock")),
            discord.SelectOption(label="Auto Clear Chat", value="chat_clear", description="Turn automatic message clearing on or off", emoji=em.get("tv_chat_clear")),
        ]
        super().__init__(
            placeholder="Manage your room chat",
            min_values=1,
            max_values=1,
            options=options,
            custom_id="tv_select_chat",
        )

    async def callback(self, interaction: discord.Interaction):
        res = await validate_room(self.bot, interaction)
        if not res:
            return
        channel, state = res
        guild = interaction.guild
        assert guild is not None
        choice = self.values[0]

        if choice in {"chat_mute", "chat_unmute"}:
            await interaction.response.send_message(
                "Choose a member:", view=MemberActionView(self.bot, channel, state, choice), ephemeral=True
            )
        elif choice == "chat_open":
            state.chat_locked = False
            await channel.set_permissions(guild.default_role, send_messages=True)
            await interaction.response.send_message("Room chat is now **open** for everyone.", ephemeral=True)
        elif choice == "chat_lock":
            state.chat_locked = True
            await channel.set_permissions(guild.default_role, send_messages=False)
            owner = guild.get_member(state.owner_id)
            if owner:
                await channel.set_permissions(owner, send_messages=True)
            for uid in state.trusted:
                m = guild.get_member(uid)
                if m:
                    await channel.set_permissions(m, send_messages=True)
            await interaction.response.send_message(
                "Room chat is now **locked** (owner & trusted only).", ephemeral=True
            )
        elif choice == "chat_clear":
            state.auto_clear = not state.auto_clear
            status = "ON (messages auto-delete after 10s)" if state.auto_clear else "OFF"
            await interaction.response.send_message(
                f"Auto Clear Chat is now **{status}**.", ephemeral=True
            )


class ReportVandalismButton(discord.ui.Button):
    def __init__(self, bot: "TempVoiceBot"):
        self.bot = bot
        super().__init__(
            label="Report Vandalism",
            style=discord.ButtonStyle.secondary,
            custom_id="tv_report_vandalism",
        )

    async def callback(self, interaction: discord.Interaction):
        member = interaction.user
        if not isinstance(member, discord.Member) or not member.voice or not member.voice.channel:
            await interaction.response.send_message(
                "Join the voice room you want to report first.", ephemeral=True
            )
            return
        channel = member.voice.channel
        if not isinstance(channel, discord.VoiceChannel) or channel.id not in self.bot.rooms:
            await interaction.response.send_message(
                "You can only report issues inside a temporary voice room.", ephemeral=True
            )
            return
        await interaction.response.send_modal(ReportModal(self.bot, channel))


# =========================================================
# لوحة Components v2 (LayoutView)
# =========================================================
class TempVoiceLayoutView(discord.ui.LayoutView):
    def __init__(self, bot: "TempVoiceBot", hub_mention: str, guild_icon_url: Optional[str] = None):
        super().__init__(timeout=None)
        self.bot = bot

        header_text = discord.ui.TextDisplay(
            "## Your Voice Room\n"
            "Welcome to the temporary, if you want to edit your room "
            "details pick what you need from the options below.\n"
            f"Join {hub_mention} to create your room, then control it from here."
        )

        if guild_icon_url:
            header_section = discord.ui.Section(
                header_text,
                accessory=discord.ui.Thumbnail(media=guild_icon_url),
            )
            container_items = [header_section]
        else:
            container_items = [header_text]

        container_items.extend([
            discord.ui.Separator(spacing=discord.SeparatorSpacing.small),
            discord.ui.TextDisplay(
                "### Room Commands\n"
                "Use the room controls or member controls below to manage your room."
            ),
            discord.ui.ActionRow(LookSelect(bot)),
            discord.ui.ActionRow(AccessSelect(bot)),
            discord.ui.ActionRow(ChatSelect(bot)),
            discord.ui.ActionRow(ReportVandalismButton(bot)),
        ])

        container = discord.ui.Container(*container_items, accent_color=0x2B2D31)
        self.add_item(container)


class TempVoiceBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.guilds = True
        intents.members = True
        intents.voice_states = True
        intents.message_content = True
        super().__init__(command_prefix="-", intents=intents)
        self.config = load_config()
        self.rooms: Dict[int, RoomState] = {}
        self.creating_users: Set[int] = set()
        self.emoji_objects: Dict[str, discord.Emoji] = {}

    def em_str(self, name: str, fallback: str = "") -> str:
        em = self.emoji_objects.get(name)
        return str(em) if em else self.config.get("emojis", {}).get(name, fallback)

    async def sync_application_emojis(self):
        try:
            existing = await self.fetch_application_emojis()
        except Exception as exc:
            print(f"Could not fetch application emojis: {exc}")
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
                await asyncio.sleep(0.4)
            except Exception as exc:
                print(f"Failed to sync SVG emoji '{name}': {exc}")

        async with aiohttp.ClientSession() as session:
            for name, url in CDN_ICONS.items():
                if name in by_name:
                    self.emoji_objects[name] = by_name[name]
                    self.config["emojis"][name] = str(by_name[name])
                    continue
                try:
                    async with session.get(url) as resp:
                        if resp.status == 200:
                            img_bytes = await resp.read()
                            created = await self.create_application_emoji(name=name, image=img_bytes)
                            self.emoji_objects[name] = created
                            self.config["emojis"][name] = str(created)
                            await asyncio.sleep(0.4)
                except Exception as exc:
                    print(f"Failed to sync CDN emoji '{name}': {exc}")

        save_config(self.config)
        print(f"Synced {len(self.emoji_objects)}/25 icons.")

    async def send_create_log(
        self,
        guild: discord.Guild,
        member: discord.Member,
        temp_channel: discord.VoiceChannel,
        hub_channel: discord.VoiceChannel,
    ):
        log_id = int(self.config.get("log_create_channel_id", 0))
        if not log_id:
            return
        log_ch = guild.get_channel(log_id)
        if not isinstance(log_ch, discord.TextChannel):
            return

        now_ts = int(time.time())
        limit_str = "No limit" if temp_channel.user_limit == 0 else str(temp_channel.user_limit)
        cat_text = (
            f"#{temp_channel.category.name}\n`{temp_channel.category.name} • {temp_channel.category.id}`"
            if temp_channel.category
            else "`None`"
        )

        embed = discord.Embed(
            title="Temporary Room Created",
            description=f"{member.mention} created {temp_channel.mention}.",
            color=0x2ECC71,
            timestamp=discord.utils.utcnow(),
        )
        if guild.icon:
            embed.set_author(name="Room created", icon_url=guild.icon.url)
        else:
            embed.set_author(name="Room created")

        embed.add_field(name="Owner", value=f"{member.mention}\n`{member.name} • {member.id}`", inline=False)
        embed.add_field(name="Voice Channel", value=f"{temp_channel.mention}\n`{temp_channel.name} • {temp_channel.id}`", inline=False)
        embed.add_field(name="Category", value=cat_text, inline=False)
        embed.add_field(name="Created From", value=f"{hub_channel.mention}\n`{hub_channel.name} • {hub_channel.id}`", inline=False)
        embed.add_field(name="Initial Limit", value=f"`{limit_str}`", inline=False)
        embed.add_field(name="Time", value=f"<t:{now_ts}:F>\n<t:{now_ts}:R>", inline=False)
        embed.set_footer(text=f"Room ID: {temp_channel.id}")

        try:
            await log_ch.send(embed=embed)
        except discord.Forbidden:
            pass

    async def send_delete_log(
        self,
        guild: discord.Guild,
        channel_id: int,
        room_name: str,
        owner_id: int,
    ):
        log_id = int(self.config.get("log_delete_channel_id", 0))
        if not log_id:
            return
        log_ch = guild.get_channel(log_id)
        if not isinstance(log_ch, discord.TextChannel):
            return

        trash_em = self.em_str("tv_trash", "")
        room_em = self.em_str("tv_room", "")
        crown_em = self.em_str("tv_crown", "")

        title_prefix = f"{trash_em} " if trash_em else ""
        room_prefix = f"{room_em} " if room_em else ""
        crown_prefix = f"{crown_em} " if crown_em else ""

        embed = discord.Embed(
            title=f"{title_prefix}Room Deleted",
            description=(
                f"{room_prefix}**Room:** <#{channel_id}> ({room_name})\n"
                f"{crown_prefix}**Owner:** <@{owner_id}>"
            ),
            color=0x2B2D31,
            timestamp=discord.utils.utcnow(),
        )
        embed.set_footer(text=guild.name)

        try:
            await log_ch.send(embed=embed)
        except discord.Forbidden:
            pass

    async def setup_hook(self):
        await self.sync_application_emojis()
        hub_id = int(self.config.get("hub_channel_id", 0))
        hub_mention = f"<#{hub_id}>" if hub_id else "#hub"
        self.add_view(TempVoiceLayoutView(self, hub_mention=hub_mention))
        await self.tree.sync()

    async def on_ready(self):
        print(f"Logged in as {self.user} (ID: {self.user.id})")


bot = TempVoiceBot()


@bot.tree.command(name="setup_voice", description="Setup Temporary Voice Hub, Control Panel, and Logs")
@discord.app_commands.default_permissions(administrator=True)
async def setup_voice(
    interaction: discord.Interaction,
    hub_channel: discord.VoiceChannel,
    category: Optional[discord.CategoryChannel] = None,
    log_create_channel: Optional[discord.TextChannel] = None,
    log_delete_channel: Optional[discord.TextChannel] = None,
    report_channel: Optional[discord.TextChannel] = None,
):
    bot.config["hub_channel_id"] = hub_channel.id
    bot.config["category_id"] = category.id if category else 0
    bot.config["log_create_channel_id"] = log_create_channel.id if log_create_channel else 0
    bot.config["log_delete_channel_id"] = log_delete_channel.id if log_delete_channel else 0
    bot.config["report_channel_id"] = report_channel.id if report_channel else 0
    save_config(bot.config)

    guild = interaction.guild
    room_em = bot.em_str("tv_room", "")
    hub_mention = f"{room_em} {hub_channel.mention}".strip()
    icon_url = guild.icon.url if (guild and guild.icon) else None

    view = TempVoiceLayoutView(bot, hub_mention=hub_mention, guild_icon_url=icon_url)
    await interaction.response.send_message(view=view)


@bot.event
async def on_message(message: discord.Message):
    if message.author.bot:
        return
    if isinstance(message.channel, discord.VoiceChannel):
        state = bot.rooms.get(message.channel.id)
        if state and state.auto_clear:
            await asyncio.sleep(10)
            try:
                await message.delete()
            except (discord.NotFound, discord.Forbidden):
                pass
    await bot.process_commands(message)


@bot.event
async def on_voice_state_update(
    member: discord.Member,
    before: discord.VoiceState,
    after: discord.VoiceState,
):
    hub_id = int(bot.config.get("hub_channel_id", 0))
    guild = member.guild

    # 1. حذف الروم المؤقت فوراً إذا لم يبقَ فيه أعضاء بشريون
    if before.channel and before.channel.id in bot.rooms:
        before_ch = before.channel
        if isinstance(before_ch, discord.VoiceChannel):
            human_members = [m for m in before_ch.members if not m.bot]
            if len(human_members) == 0:
                state = bot.rooms.pop(before_ch.id, None)
                channel_id = before_ch.id
                room_name = state.room_name if state else before_ch.name
                owner_id = state.owner_id if state else member.id
                try:
                    await before_ch.delete(reason="Temporary voice channel empty")
                except (discord.NotFound, discord.Forbidden):
                    pass
                await bot.send_delete_log(guild, channel_id, room_name, owner_id)

    # 2. إنشاء روم مؤقت جديد عند دخول قناة الهب
    if after.channel and after.channel.id == hub_id:
        if member.bot or member.id in bot.creating_users:
            return

        bot.creating_users.add(member.id)
        try:
            cat_id = int(bot.config.get("category_id", 0))
            category = guild.get_channel(cat_id) if cat_id else after.channel.category
            if category is not None and not isinstance(category, discord.CategoryChannel):
                category = after.channel.category

            name_fmt = bot.config.get("temp_name_format", "{user}'s Room")
            room_name = name_fmt.format(user=member.display_name)
            temp_channel = await guild.create_voice_channel(
                name=room_name,
                category=category,
            )
            await temp_channel.set_permissions(
                member,
                connect=True,
                view_channel=True,
                manage_channels=True,
                send_messages=True,
            )
            bot.rooms[temp_channel.id] = RoomState(owner_id=member.id, room_name=room_name)

            if member.voice and member.voice.channel and member.voice.channel.id == hub_id:
                try:
                    await member.move_to(temp_channel)
                except (discord.HTTPException, discord.Forbidden):
                    pass

            await bot.send_create_log(guild, member, temp_channel, after.channel)
        finally:
            bot.creating_users.discard(member.id)


def main():
    token = os.getenv("DISCORD_TOKEN", "").strip()
    if not token:
        raise RuntimeError("Missing DISCORD_TOKEN environment variable")
    start_health_server()
    bot.run(token)


if __name__ == "__main__":
    main()
