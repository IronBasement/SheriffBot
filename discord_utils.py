import discord
import time
from zoneinfo import ZoneInfo
import datetime as dt
from discord.ext import commands, tasks
from discord import AuditLogAction, app_commands, MessageType
from datetime import datetime, timezone, timedelta
from config import cfg
import collections
from twitch_utils import *
LA_TZ = ZoneInfo("America/Los_Angeles")






class Client(discord.Client):

    def __init__(self, intents):
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)

    async def setup_hook(self) -> None:
        """
        Called by discord.py before on_ready.
        Perfect place to sync slash commands.
        """
        print("IN SETUP HOOK")
        # Sync commands to a single guild for instant updates during dev
        for server in cfg["servers"]:
            guild = discord.Object(id=server)

            # Sync only to this guild (fast)
            self.tree.copy_global_to(guild=guild)
            synced = await self.tree.sync(guild=guild)

            print(f"Synced {len(synced)} commands to guild {server}")



    async def live_alert(self, config):
        message = config["message"]+" https://twitch.tv/"+config["login"]
        print(message)
        if config.get("role_id"): message = f"<@&{config["role_id"]}> {message}"
        print(message,allowed_mentions=AllowedMentions(everyone=True))
        ch = self.get_channel(config["channel_id"])

        if ch is None:
            ch = await self.fetch_channel(config["channel_id"])

        await ch.send(message,allowed_mentions=AllowedMentions(everyone=True))


    async def vid_alert(self):
        message="@everyone Check out the newest video and show some support! https://youtube.com/shorts/z-uJ6oAYH4o"
        ch = self.get_channel(1420243964614938674)
        if ch is None:
            ch = await self.fetch_channel(1420243964614938674)
        print(ch)
        print("SENDING NOW")
        await ch.send(message)


    async def user_report(self):

        channel = client.get_channel(1437880676656349224)

        all_messages = []
        last_message = None

        while True:
            batch = []

            async for message in channel.history(
                limit=100,
                before=last_message
            ):
                batch.append(message)

            if not batch:
                break

            all_messages.extend(batch)
            last_message = batch[-1]

            print(f"Fetched {len(batch)} messages")

        counts = defaultdict(lambda: {"joined": 0, "left": 0})
        for message in all_messages:
            # created_at is timezone-aware UTC in discord.py
            dt = message.created_at.astimezone(timezone.utc)
            month_key = f"{dt.year:04d}-{dt.month:02d}"

            # Look in embed titles (your case)
            left_event = False
            for embed in message.embeds:
                if embed.title and "member left" in embed.title.lower():
                    counts[month_key]["left"] += 1

                if embed.title and "member joined" in embed.title.lower():
                    counts[month_key]["joined"] += 1


        for month, n in dict(sorted(counts.items())).items():
            print(f"{month} Joined: {n['joined']}  Left: {n['left']}")

    async def on_ready(self):
        self.message_count = 0
        self.recents = collections.deque(maxlen=10)
#        self.nightly_check.start()
#        await self.user_report()
        print(f"Logged in as {self.user}")


    async def get_alert_channel(self, guild: discord.Guild) -> discord.TextChannel | None:
        """Return the log channel for this guild, creating it if needed."""
        id = str(guild.id)
        log_ch = discord.utils.get(guild.text_channels, name=cfg["servers"][id]["alert_channel"])

        if log_ch:
            return log_ch
            
        try:
            log_ch = await guild.create_text_channel(cfg["servers"][id]["alert_channel"])
            return log_ch
        except discord.Forbidden:
            print(f"[WARN] Missing permission to create {cfg["servers"][id]["alert_channel"]} in {guild.name}")
        except discord.HTTPException as e:
            print(f"[ERROR] Failed to create log channel: {e}")
        return None

    async def get_crit_channel(self, guild: discord.Guild) -> discord.TextChannel | None:
        """Return the critical channel for this guild, creating it if needed."""
        id = str(guild.id)
        crit_ch = discord.utils.get(guild.text_channels, name=cfg["servers"][id]["crit_channel"])
        if crit_ch:
            return crit_ch

        try:
            crit_ch = await guild.create_text_channel(cfg["servers"][id]["crit_channel"])
            return crit_ch
        except discord.Forbidden:
            print(f"[WARN] Missing permission to create {cfg["servers"][id]["crit_channel"]} in {guild.name}")
        except discord.HTTPException as e:
            print(f"[ERROR] Failed to create crit channel: {e}")
        return None


    async def get_actor(self, channel, actions):
        actor = None
        action = None
        try:
            async for entry in channel.guild.audit_logs(limit=25):
                if entry.target.id == channel.id and entry.action in actions:
                    # Only count events from the last few seconds to match this update
                    if (discord.utils.utcnow() - entry.created_at).total_seconds() < 60:
                        actor = entry.user
                        print(actor)
                        print(actor.id)
                        action = entry.action.name.replace("_", " ").title()
                        break
        except discord.Forbidden:
            return None

        try:
            return channel.guild.get_member(actor.id)
        except: 
            return None


    async def check_squirrel(self,actor):
        skip_roles = ["Squirrel","Mods","Admin"]
        for role in actor.roles:
            if str(role) in skip_roles: return True
        return False

    async def check_mod(self,actor):
        skip_roles = ["Mods","Admin"]
        for role in actor.roles:
            if str(role) in skip_roles: return True
        return False

    async def all_user_messages(self,guild: discord.Guild, user_id: int):
        """Iterate over every accessible text channel and print messages by a user."""
        msgs = []
        for channel in guild.text_channels:
            if channel.id != 1436867429912416327: 
                continue
            if not channel.permissions_for(guild.me).read_message_history:
                continue
            print(f"Scanning #{channel.name}...")
            async for msg in channel.history(limit=30, oldest_first=False):
                if msg.author.id == user_id:
                    msgs.append(msg)
        return msgs

    async def check_rate(self, window_seconds=10, threshold=20):
        """
        Returns True if more than `threshold` messages occurred within `window_seconds`.
        Assumes self.recents = deque of dicts with {'timestamp': float, 'author': str, ...}
        """
        now = time.monotonic()
        # Keep only recent entries
        recent = [m for m in self.recents if now - m["timestamp"] <= window_seconds]

        # Optionally prune self.recents to keep memory small
        self.recents = recent

        too_fast = len(recent) >= threshold

        return too_fast



    async def on_message(self, message: discord.Message):

        author = message.guild.get_member(message.author.id)
        if message.author.id == 1436822285389664276: return
        log_ch = await self.get_alert_channel(message.guild)

        # Add relevant info (store whatever you need)
        self.recents.append({
            "id": message.id,
            "author": str(message.author),
            "content": message.content,
            "channel": message.channel.name,
            "timestamp": time.monotonic(),
        })



        if await self.check_rate(): 

            embed = discord.Embed(
                title="🛑 Possible attack detected",
                color=discord.Color.red(),
                timestamp=message.created_at
            )
            embed.add_field(name="Author", value=f"{message.author} (`{message.author.id}`)", inline=False)
            embed.add_field(name="Channel", value=message.channel.mention, inline=False)
            embed.add_field(name="Content", value=message.content or "*<no text>*", inline=False)
            embed.set_footer(text=f"Message ID: {message.id}")

            # Attachments, if any
            if message.attachments:
                embed.add_field(
                    name="Attachments",
                    value="\n".join([att.url for att in message.attachments]),
                    inline=False
                )

            crit_ch = await self.get_crit_channel(message.guild)
            await crit_ch.send(embed=embed)

            await author.timeout(timedelta(seconds=600), reason="Spamming")

            msgs = await self.all_user_messages(message.guild,author.id)

            print("DELETING MESSAGE")

            for msg in msgs: await msg.delete()



        if message.guild and message.application_id:

            actor = message.guild.get_member(message.interaction_metadata.user.id)
 #           if (await self.check_squirrel(actor)): return
            print(actor)
            print(f"[app message] app_id={message.application_id} url={message.jump_url} content={message.content}")


#            await author.timeout(timedelta(seconds=10), reason="Spamming")
#            await actor.timeout(timedelta(seconds=10), reason="Spamming")

#            await message.delete()

            embed = discord.Embed(
                title="App Message detected",
                color=discord.Color.red(),
                timestamp=discord.utils.utcnow(),
            )
            embed.add_field(name="User", value=f"{actor.mention} ({actor})", inline=False)
            embed.add_field(name="App", value=f"{message.author} ({message.application})", inline=False)
            embed.add_field(name="Channel", value=f"{message.channel} (#{message.channel.name})", inline=False)

            if message.reference and message.reference.message_id:
                replied_message = await message.channel.fetch_message(message.reference.message_id)
                print(f"→ This was a reply to {replied_message.author}: {replied_message.content}")



            await log_ch.send(embed=embed)



    async def on_message_delete(self, message: discord.Message):
        # Skip system deletions or messages from bots if you want
#        if message.author.bot:
#            return

        log_ch = await self.get_alert_channel(message.guild)

        # Find who deleted it (optional)
        deleter = None
        try:
            async for entry in message.guild.audit_logs(limit=1, action=discord.AuditLogAction.message_delete):
                # If it happened within ~5 seconds, assume it's the same event
                if (entry.target.id == message.author.id and
                    (discord.utils.utcnow() - entry.created_at).total_seconds() < 5):
                    deleter = entry.user
                    break
        except discord.Forbidden:
            pass  # bot lacks View Audit Log permission


        msg = f"🗑️ **Message deleted** in {message.channel.mention}\n"
        msg += f"Author: {message.author.mention} ({message.author.id})\n"
        msg += f"Content: `{message.content}`\n"
        if deleter:
            msg += f"Deleted by: {deleter.mention}"

        await log_ch.send(msg)


    async def on_member_join(self, member: discord.Member):
        guild = member.guild
        log_ch = await self.get_alert_channel(member.guild)

        embed = discord.Embed(
            title="👋 Member Joined",
            description=f"{member.mention} ({member})",
            color=discord.Color.green()
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.add_field(name="Account Created", value=discord.utils.format_dt(member.created_at, "R"))
        embed.add_field(name="Joined Server", value=discord.utils.format_dt(member.joined_at, "R"))
        embed.set_footer(text=f"User ID: {member.id}")

        await log_ch.send(embed=embed)


    async def on_member_remove(self, member: discord.Member):
        guild = member.guild
        log_ch = await self.get_alert_channel(guild)

        embed = discord.Embed(
            title="🚪 Member Left",
            description=f"{member} ({member.id})",
            color=discord.Color.red()
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.add_field(name="Joined Server", value=discord.utils.format_dt(member.joined_at, "R") if member.joined_at else "Unknown")
        embed.add_field(name="Account Created", value=discord.utils.format_dt(member.created_at, "R"))
        embed.set_footer(text="User left or was removed")
        await log_ch.send(embed=embed)


    async def on_member_update(self, before: discord.Member, after: discord.Member):
        guild = after.guild
        log_ch = await self.get_alert_channel(guild)

        # Prepare an embed to accumulate changes
        embed = discord.Embed(
            title="🧾 Member Updated",
            description=f"{after.mention} ({after})",
            color=discord.Color.blurple()
        )
        embed.set_thumbnail(url=after.display_avatar.url)
        embed.set_footer(text=f"User ID: {after.id}")

        changes = []

        # --- Nickname change ---
        if before.nick != after.nick:
            changes.append(f"**Nickname:** `{before.nick}` → `{after.nick}`")

        # --- Role changes ---
        before_roles = set(before.roles)
        after_roles = set(after.roles)
        added = [r.mention for r in after_roles - before_roles if r.name != "@everyone"]
        removed = [r.mention for r in before_roles - after_roles if r.name != "@everyone"]

        if added:
            changes.append(f"**Roles Added:** {', '.join(added)}")
        if removed:
            changes.append(f"**Roles Removed:** {', '.join(removed)}")

        if not changes:
            return  # Nothing meaningful changed

        embed.add_field(name="Changes", value="\n".join(changes), inline=False)
        await log_ch.send(embed=embed)


    async def on_webhooks_update(self, channel: discord.abc.GuildChannel):
        guild = channel.guild
        log_ch = await self.get_alert_channel(guild)

        embed = discord.Embed(
            title="🪝 Webhook Updated",
            description=f"in {channel.mention}",
            color=discord.Color.orange()
        )

        # Try to find who created/edited/deleted it
        actor = action = target_name = None
        try:
            async for entry in guild.audit_logs(limit=1):
                if entry.action in (
                    discord.AuditLogAction.webhook_create,
                    discord.AuditLogAction.webhook_update,
                    discord.AuditLogAction.webhook_delete,
                ):
                    if (discord.utils.utcnow() - entry.created_at).total_seconds() < 5:
                        actor = entry.user
                        action = entry.action.name.replace("webhook_", "")
                        target_name = getattr(entry.target, "name", "Unknown")
                        break
        except discord.Forbidden:
            embed.add_field(name="⚠️ Note", value="Missing `View Audit Log` permission.")

        if actor:
            embed.add_field(name="Action", value=action.capitalize())
            embed.add_field(name="By", value=f"{actor.mention} ({actor})", inline=False)
            embed.add_field(name="Webhook", value=target_name, inline=False)
        else:
            embed.add_field(name="Info", value="Webhook event detected (unknown actor)")

        await log_ch.send(embed=embed)


    async def on_guild_channel_update(self, before: discord.abc.GuildChannel, after: discord.abc.GuildChannel):

        actor=await self.get_actor(after,(
                    AuditLogAction.channel_update,
                    AuditLogAction.overwrite_delete,
                    AuditLogAction.overwrite_create,
                    AuditLogAction.overwrite_update,
                ))

        if (await self.check_mod(actor)): return
        guild = after.guild
        log_channel = await self.get_alert_channel(guild)

        embed = discord.Embed(
            title="⚙️ Channel Updated",
            description=f"{after.mention} ({after.name})",
            color=discord.Color.blurple()
        )

        # Name or topic changes
        changes = []
        if before.name != after.name:
            changes.append(f"**Name:** `{before.name}` → `{after.name}`")
        if isinstance(after, discord.TextChannel):
            if before.topic != after.topic:
                changes.append(f"**Topic:** `{before.topic}` → `{after.topic}`")

        # Permission overwrites changed?
        if before.overwrites != after.overwrites:
            added, removed, modified = [], [], []
            for target, perms in after.overwrites.items():
                before_perms = before.overwrites.get(target)
                if not before_perms:
                    added.append(target.name)
                elif perms != before_perms:
                    modified.append(target.name)

            for target, perms in before.overwrites.items():
                if target not in after.overwrites:
                    removed.append(target.name)

            if added or removed or modified:
                perm_changes = []
                if added: perm_changes.append(f"🟢 Added: {', '.join(added)}")
                if removed: perm_changes.append(f"🔴 Removed: {', '.join(removed)}")
                if modified: perm_changes.append(f"🟡 Modified: {', '.join(modified)}")
                changes.append("**Permission Overwrites Changed:**\n" + "\n".join(perm_changes))

        if not changes:
            return  # Nothing relevant

        # Build the embed
        embed = discord.Embed(
            title="⚙️ Channel Updated",
            description=f"{after.mention} ({after.name})",
            color=discord.Color.orange(),
        )
        embed.add_field(name="Changes", value="\n".join(changes), inline=False)

        if actor:
            embed.add_field(name="Updated by", value=actor.mention, inline=True)
        else:
            embed.set_footer(text="Actor unknown (missing permission or delayed audit entry)")

        await log_channel.send(embed=embed)


    async def on_guild_channel_create(self, channel: discord.abc.GuildChannel):
        guild = channel.guild
        log_channel = await self.get_alert_channel(guild)


        actor=await self.get_actor(channel,(discord.AuditLogAction.channel_create,))

        # Build log embed
        embed = discord.Embed(
            title="🆕 Channel Created",
            description=f"{channel.mention} (`{channel.name}`)",
            color=discord.Color.green(),
        )
        embed.add_field(name="Type", value=str(channel.type).title(), inline=True)
        if channel.category:
            embed.add_field(name="Category", value=channel.category.name, inline=True)

        if actor:
            embed.add_field(name="Created by", value=actor.mention, inline=False)
        else:
            embed.set_footer(text="Creator unknown (no audit access or too old)")

        await log_channel.send(embed=embed)



    async def on_guild_channel_delete(self, channel: discord.abc.GuildChannel):
        guild = channel.guild
        log_channel = await self.get_alert_channel(guild)


        actor=await self.get_actor(channel,(discord.AuditLogAction.channel_delete,))

        # Build log embed
        embed = discord.Embed(
            title="🆕 Channel Deleted",
            description=f"{channel.mention} (`{channel.name}`)",
            color=discord.Color.red(),
        )
        embed.add_field(name="Type", value=str(channel.type).title(), inline=True)
        if channel.category:
            embed.add_field(name="Category", value=channel.category.name, inline=True)

        if actor:
            embed.add_field(name="Deleted by", value=actor.mention, inline=False)
        else:
            embed.set_footer(text="Creator unknown (no audit access or too old)")

        await log_channel.send(embed=embed)



    async def on_guild_role_create(self, role: discord.Role):

        actor=await self.get_actor(role,(discord.AuditLogAction.role_create,))
        if (await self.check_mod(actor)): return
        guild = role.guild
        log_ch = await self.get_alert_channel(guild)


        # build embed
        embed = discord.Embed(
            title="🆕 Role Created",
            description=f"{role.mention} (`{role.name}`)",
            color=discord.Color.green(),
            timestamp=discord.utils.utcnow(),
        )
        embed.add_field(name="ID", value=str(role.id), inline=True)
        embed.add_field(name="Color", value=str(role.color), inline=True)
        embed.add_field(name="Position", value=str(role.position), inline=True)
        embed.add_field(name="Hoisted", value=str(role.hoist), inline=True)
        embed.add_field(name="Mentionable", value=str(role.mentionable), inline=True)


        if actor:
            mention = actor.mention if hasattr(actor, "mention") else str(actor)
            embed.add_field(name="Created by", value=mention, inline=False)
        else:
            embed.add_field(name="Created by", value="Unknown (no audit access or delayed entry)", inline=False)

        await log_ch.send(embed=embed)



    async def on_guild_role_update(self, role: discord.Role):

        actor=await self.get_actor(role,(discord.AuditLogAction.role_create,))
        if (await self.check_mod(actor)): return
        guild = role.guild
        log_ch = await self.get_alert_channel(guild)

        # build embed
        embed = discord.Embed(
            title="🆕 Role Updated",
            description=f"{role.mention} (`{role.name}`)",
            color=discord.Color.green(),
            timestamp=discord.utils.utcnow(),
        )
        embed.add_field(name="ID", value=str(role.id), inline=True)
        embed.add_field(name="Color", value=str(role.color), inline=True)
        embed.add_field(name="Position", value=str(role.position), inline=True)
        embed.add_field(name="Hoisted", value=str(role.hoist), inline=True)
        embed.add_field(name="Mentionable", value=str(role.mentionable), inline=True)


        if actor:
            mention = actor.mention if hasattr(actor, "mention") else str(actor)
            embed.add_field(name="Created by", value=mention, inline=False)
        else:
            embed.add_field(name="Created by", value="Unknown (no audit access or delayed entry)", inline=False)

        await log_ch.send(embed=embed)


    async def on_guild_role_update(self, before: discord.Role, after: discord.Role):

        guild = after.guild
        actor=await self.get_actor(after,(discord.AuditLogAction.role_update,))
        if (await self.check_mod(actor)): return
        log_ch = await self.get_alert_channel(after.guild)
        
        # detect changes
        changes = []
        if before.name != after.name:
            changes.append(f"**Name:** `{before.name}` → `{after.name}`")
        if before.color != after.color:
            changes.append(f"**Color:** `{before.color}` → `{after.color}`")
        if before.hoist != after.hoist:
            changes.append(f"**Hoisted:** `{before.hoist}` → `{after.hoist}`")
        if before.mentionable != after.mentionable:
            changes.append(f"**Mentionable:** `{before.mentionable}` → `{after.mentionable}`")
        if before.permissions != after.permissions:
            before_perms = [p[0] for p in before.permissions if p[1]]
            after_perms = [p[0] for p in after.permissions if p[1]]
            added = [p for p in after_perms if p not in before_perms]
            removed = [p for p in before_perms if p not in after_perms]
            if added or removed:
                diff_text = []
                if added:
                    diff_text.append("🟢 **Added:** " + ", ".join(added))
                if removed:
                    diff_text.append("🔴 **Removed:** " + ", ".join(removed))
                changes.append("**Permissions Changed:**\n" + "\n".join(diff_text))

        if not changes:
            return  # nothing significant changed

        # build embed
        embed = discord.Embed(
            title="⚙️ Role Updated",
            description=f"{after.mention} (`{after.name}`)",
            color=discord.Color.orange(),
            timestamp=discord.utils.utcnow(),
        )
        embed.add_field(name="Changes", value="\n".join(changes), inline=False)

        if actor:
            mention = actor.mention if hasattr(actor, "mention") else str(actor)
            embed.add_field(name="Updated by", value=mention, inline=False)
        else:
            embed.add_field(name="Updated by", value="Unknown (no audit access or delayed entry)", inline=False)

        await log_ch.send(embed=embed)



    async def on_interaction(self, inter: discord.Interaction):

        print("INTERACTION")

        log_ch = await self.get_alert_channel(inter.guild)

        itype = inter.type  # InteractionType
        user = inter.user
        channel = inter.channel

        # Basic embed scaffold
        embed = discord.Embed(
            title="🧩 Interaction",
            color=discord.Color.blurple(),
            timestamp=discord.utils.utcnow(),
        )
        embed.add_field(name="User", value=f"{user.mention} ({user})", inline=False)
        embed.add_field(name="Channel", value=f"{channel.mention} (#{channel.name})", inline=False)

        # Optional latency/age (how long since Discord created the interaction)
        try:
            created = inter.created_at  # available in discord.py 2.x
            delta = (discord.utils.utcnow() - created).total_seconds()
            embed.add_field(name="Age", value=f"{delta:.2f}s", inline=True)
        except Exception:
            pass

        data = inter.data or {}

        if itype is discord.InteractionType.application_command:
            # Slash / user / message commands all come here
            # For slash commands, you may have inter.command set; raw name is in data["name"]
            name = getattr(inter.command, "name", None) or data.get("name")
            # Collect options if present
            options = []
            for opt in data.get("options", []):
                # Handles subcommands/subcommand groups by flattening
                if opt.get("type") in (1, 2):  # SUB_COMMAND or SUB_COMMAND_GROUP
                    sub_name = opt.get("name")
                    inner = ", ".join(f"{o.get('name')}={o.get('value')}" for o in opt.get("options", []))
                    options.append(f"{sub_name}({inner})" if inner else sub_name)
                else:
                    options.append(f"{opt.get('name')}={opt.get('value')}")
            opt_text = ", ".join(options) if options else "—"

            embed.title = "🧩 Slash Command"
            embed.add_field(name="Command", value=f"`/{name}`", inline=True)
            embed.add_field(name="Options", value=f"`/{opt_text}`", inline=False)

        elif itype is discord.InteractionType.component:
            # Buttons & select menus
            custom_id = data.get("custom_id")
            values = data.get("values")  # for selects
            comp_type = data.get("component_type")  # 2=button, 3=string select, 5=user select, etc.

            embed.title = "🧩 Component Interaction"
            embed.add_field(name="Component Type", value=str(comp_type), inline=True)
            embed.add_field(name="Custom ID", value=f"`{self._safe(custom_id)}`", inline=True)
            if values:
                embed.add_field(name="Values", value=", ".join(map(str, values)), inline=False)

            # If this originated from a message, link it
            if inter.message:
                embed.add_field(name="Message", value=f"[jump]({inter.message.jump_url})", inline=False)

        elif itype is discord.InteractionType.modal_submit:
            # Modal submissions: fields come in nested components
            fields = []
            for row in data.get("components", []):
                for comp in row.get("components", []):
                    label = comp.get("label")
                    value = comp.get("value")
                    custom_id = comp.get("custom_id")
                    fields.append(f"**{self._safe(label)}** (`{self._safe(custom_id)}`): {self._safe(value)}")
            embed.title = "🧩 Modal Submit"
            embed.add_field(name="Fields", value="\n".join(fields) if fields else "—", inline=False)

        else:
            # Other interaction types (autocomplete, ping, etc.)
            embed.title = f"🧩 Interaction ({itype.name})"
            embed.add_field(name="Raw Data", value="```json\n" + str(data)[:1000] + "\n```", inline=False)

        await log_ch.send(embed=embed)


    @tasks.loop(time=dt.time(hour=11, minute=00, tzinfo=LA_TZ))
    async def nightly_check(self):
        """Runs every day at 4am America/Los_Angeles."""
        print("Running nightly new user check…")
        now = dt.datetime.now(dt.timezone.utc)
        delta = now - dt.timedelta(days=3)

        for guild in self.guilds:
            community = discord.utils.get(guild.roles, name="Community")
            for member in guild.members:
                if any(role.name == "Fox" for role in member.roles): continue
                if member.joined_at and member.joined_at > delta: await member.add_roles(community)


    async def joined(self):
        guild = self.get_guild(int(cfg["guild"]))
        async for m in guild.fetch_members(limit=None):
            joined = m.joined_at.isoformat() if m.joined_at else ""
            created = m.created_at.isoformat(),
            print(m)
            print("joined: "+str(joined)+"|created: "+str(created))


    async def spam(self):
        guild = self.get_guild(int(cfg["guild"]))
        channel = self.get_channel(cfg["spam_channel"])
        for i in range(1,50):
            channel.send("SPAM")
        await self.close()



async def get_alert_channel(guild: discord.Guild) -> discord.TextChannel | None:
    """Return the log channel for this guild, creating it if needed."""
    discord.utils.get(guild.text_channels, name=cfg["servers"][guild.id]["alert_channel"])
    return
    log_ch = discord.utils.get(guild.text_channels, name=cfg["servers"][guild.id]["alert_channel"])
    if log_ch:
        return log_ch

    try:
        log_ch = await guild.create_text_channel(cfg["servers"][guild.id]["alert_channel"])
        return log_ch
    except discord.Forbidden:
        print(f"[WARN] Missing permission to create {cfg["servers"][guild.id]["alert_channel"]} in {guild.name}")
    except discord.HTTPException as e:
        print(f"[ERROR] Failed to create log channel: {e}")
    return None




async def perms(val, guild):
    #guild = self.get_guild(int(GUILD_ID))
    # Get the role (by name or ID)
    id = str(guild.id)
    community = discord.utils.get(guild.roles, name=cfg["servers"][id]["community_role"])
    comPerms = community.permissions
    comPerms.update(
        send_messages=val,
        create_instant_invite=val,
        change_nickname=val,
        create_public_threads=val,
        send_messages_in_threads=val,
        embed_links=val,
        attach_files=val,
        add_reactions=val,
        use_external_emojis=val,
        use_external_stickers=val,
        send_tts_messages=val,
        send_voice_messages=val,
    ) 
    await community.edit(permissions=comPerms, reason="Adjust role base permissions")
    # role = guild.get_role(ROLE_ID)

    if not cfg["servers"][id]["privileged_role"]: return

    # Start from current perms, then tweak
    privileged = discord.utils.get(guild.roles, name=cfg["servers"][id]["privileged_role"])
    privPerms = privileged.permissions
    priv_perms.update(
        send_messages=val,
        use_application_commands=val,
        create_instant_invite=val,
        change_nickname=val,
        create_public_threads=val,
        send_messages_in_threads=val,
        embed_links=val,
        attach_files=val,
        add_reactions=val,
        use_external_emojis=val,
        use_external_stickers=val,
        send_tts_messages=val,
        send_voice_messages=val,
        use_application_messages=val,
        use_external_apps=val,
        use_activities=val,
    )

    await privileged.edit(permissions=sqPerms, reason="Adjust role base permissions")
    print(f"Updated base permissions")

