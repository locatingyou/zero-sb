import discord
from discord.ext import commands
import asyncio
from datetime import datetime


class Moderation(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.deleted_messages = {}
        self.edited_messages = {}
        self.afk_status = None
        self.afk_time = None

    # === SNIPE COMMANDS ===
    @commands.Cog.listener()
    async def on_message_delete(self, message):
        """Store deleted messages for snipe"""
        if message.author.bot:
            return
        self.deleted_messages[message.channel.id] = {
            'content': message.content,
            'author': message.author,
            'created_at': message.created_at,
            'attachments': [att.url for att in message.attachments]
        }

    @commands.Cog.listener()
    async def on_message_edit(self, before, after):
        """Store edited messages for editsnipe"""
        if before.author.bot or before.content == after.content:
            return
        self.edited_messages[before.channel.id] = {
            'before': before.content,
            'after': after.content,
            'author': before.author,
            'edited_at': datetime.utcnow()
        }

    @commands.command()
    async def snipe(self, ctx):
        """Show the last deleted message in this channel"""
        if ctx.channel.id not in self.deleted_messages:
            await ctx.send("❌ No deleted messages to snipe!")
            return
        
        data = self.deleted_messages[ctx.channel.id]
        msg = f"```js\n{data['author']} deleted:\n{data['content']}```"
        
        if data['attachments']:
            msg += f"\n\n**Attachments:** {', '.join(data['attachments'])}"
        
        await ctx.send(msg)

    @commands.command()
    async def editsnipe(self, ctx):
        """Show the last edited message in this channel"""
        if ctx.channel.id not in self.edited_messages:
            await ctx.send("❌ No edited messages to snipe!")
            return
        
        data = self.edited_messages[ctx.channel.id]
        msg = f"```js\n{data['author']} edited:\nBefore: {data['before']}\nAfter: {data['after']}```"
        await ctx.send(msg)

    # === AFK COMMAND ===
    @commands.command()
    async def afk(self, ctx, *, reason: str = "AFK"):
        """Set AFK status with auto-reply"""
        if self.afk_status:
            self.afk_status = None
            self.afk_time = None
        else:
            self.afk_status = reason
            self.afk_time = datetime.utcnow()

    @commands.Cog.listener()
    async def on_message(self, message):
        """Handle AFK mentions"""
        if message.author.id == self.bot.user.id:
            # If we sent a message, remove AFK
            if self.afk_status and not message.content.startswith(self.bot.command_prefix):
                self.afk_status = None
                self.afk_time = None
                try:
                    await message.channel.send("Welcome back! AFK status removed.", delete_after=5)
                except:
                    pass
        
        # If someone mentions us while we're AFK
        if self.bot.user in message.mentions and self.afk_status:
            try:
                time_diff = (datetime.utcnow() - self.afk_time).total_seconds()
                hours = int(time_diff // 3600)
                minutes = int((time_diff % 3600) // 60)
                
                time_str = f"{hours}h {minutes}m" if hours > 0 else f"{minutes}m"
                await message.channel.send(f"💤 I'm currently AFK: {self.afk_status} (since {time_str} ago)")
            except:
                pass

    # === MASS BAN ===
    @commands.command()
    async def massban(self, ctx, *members: discord.Member):
        """Ban multiple users. Usage: !massban @user1 @user2 @user3"""
        if not ctx.guild:
            await ctx.send("❌ This command must be used in a server!")
            return
        
        if not members:
            await ctx.send("❌ Please mention users to ban!")
            return
        
        confirm_msg = await ctx.send(f"⚠️ About to ban {len(members)} members. React with ✅ to confirm.")
        await confirm_msg.add_reaction("✅")
        
        def check(reaction, user):
            return user == ctx.author and str(reaction.emoji) == "✅" and reaction.message.id == confirm_msg.id
        
        try:
            await self.bot.wait_for('reaction_add', timeout=30.0, check=check)
        except asyncio.TimeoutError:
            await ctx.send("❌ Timed out. Mass ban cancelled.")
            return
        
        success = 0
        failed = 0
        
        for member in members:
            try:
                await ctx.guild.ban(member, reason=f"Mass ban by {ctx.author}")
                success += 1
            except Exception as e:
                failed += 1
        
        await ctx.send(f"✅ Mass ban complete! Banned: {success} | Failed: {failed}")

    # === MASS KICK ===
    @commands.command()
    async def masskick(self, ctx, *members: discord.Member):
        """Kick multiple users. Usage: !masskick @user1 @user2 @user3"""
        if not ctx.guild:
            await ctx.send("❌ This command must be used in a server!")
            return
        
        if not members:
            await ctx.send("❌ Please mention users to kick!")
            return
        
        confirm_msg = await ctx.send(f"⚠️ About to kick {len(members)} members. React with ✅ to confirm.")
        await confirm_msg.add_reaction("✅")
        
        def check(reaction, user):
            return user == ctx.author and str(reaction.emoji) == "✅" and reaction.message.id == confirm_msg.id
        
        try:
            await self.bot.wait_for('reaction_add', timeout=30.0, check=check)
        except asyncio.TimeoutError:
            await ctx.send("❌ Timed out. Mass kick cancelled.")
            return
        
        success = 0
        failed = 0
        
        for member in members:
            try:
                await ctx.guild.kick(member, reason=f"Mass kick by {ctx.author}")
                success += 1
            except Exception as e:
                failed += 1
        
        await ctx.send(f"✅ Mass kick complete! Kicked: {success} | Failed: {failed}")

    # === CLONE CHANNEL ===
    @commands.command()
    async def clone(self, ctx, channel: discord.TextChannel = None):
        """Clone a channel. Usage: !clone #channel"""
        if not ctx.guild:
            await ctx.send("❌ This command must be used in a server!")
            return
        
        channel = channel or ctx.channel
        
        try:
            new_channel = await channel.clone(reason=f"Channel cloned by {ctx.author}")
            await ctx.send(f"✅ Channel cloned: {new_channel.mention}")
        except Exception as e:
            await ctx.send(f"❌ Failed to clone channel: {e}")

    # === NUKE CHANNEL ===
    @commands.command()
    async def nuke(self, ctx):
        """Delete and recreate the current channel"""
        if not ctx.guild:
            await ctx.send("❌ This command must be used in a server!")
            return
        
        confirm_msg = await ctx.send(f"⚠️ About to nuke {ctx.channel.mention}. React with ✅ to confirm.")
        await confirm_msg.add_reaction("✅")
        
        def check(reaction, user):
            return user == ctx.author and str(reaction.emoji) == "✅" and reaction.message.id == confirm_msg.id
        
        try:
            await self.bot.wait_for('reaction_add', timeout=30.0, check=check)
        except asyncio.TimeoutError:
            await ctx.send("❌ Timed out. Nuke cancelled.")
            return
        
        try:
            position = ctx.channel.position
            new_channel = await ctx.channel.clone(reason=f"Channel nuked by {ctx.author}")
            await ctx.channel.delete()
            await new_channel.edit(position=position)
            await new_channel.send("💥 Channel nuked!")
        except Exception as e:
            await ctx.send(f"❌ Failed to nuke channel: {e}")

    # === SLOWMODE ===
    @commands.command()
    async def slowmode(self, ctx, seconds: int = 0):
        """Set channel slowmode. Usage: !slowmode <seconds>"""
        if not ctx.guild:
            await ctx.send("❌ This command must be used in a server!")
            return
        
        try:
            await ctx.channel.edit(slowmode_delay=seconds)
            if seconds == 0:
                await ctx.send("✅ Slowmode disabled")
            else:
                await ctx.send(f"✅ Slowmode set to {seconds} seconds")
        except Exception as e:
            await ctx.send(f"❌ Failed to set slowmode: {e}")

    # === LOCKDOWN ===
    @commands.command()
    async def lockdown(self, ctx):
        """Lock/unlock the current channel"""
        if not ctx.guild:
            await ctx.send("❌ This command must be used in a server!")
            return
        
        try:
            overwrite = ctx.channel.overwrites_for(ctx.guild.default_role)
            
            if overwrite.send_messages == False:
                # Unlock
                overwrite.send_messages = None
                await ctx.channel.set_permissions(ctx.guild.default_role, overwrite=overwrite)
                await ctx.send("🔓 Channel unlocked")
            else:
                # Lock
                overwrite.send_messages = False
                await ctx.channel.set_permissions(ctx.guild.default_role, overwrite=overwrite)
                await ctx.send("🔒 Channel locked")
        except Exception as e:
            await ctx.send(f"❌ Failed to lock/unlock channel: {e}")

async def setup(bot):
    await bot.add_cog(Moderation(bot))
