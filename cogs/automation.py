import discord
from discord.ext import commands
import logging
import re
import asyncio
import aiohttp
import urllib.parse
import requests
import random

packs = [
    "# {mention} YOU'RE A CUCK",
    "# {mention} YOU'RE HOMELESS",
    "# {mention} YOU'RE A BUM ASS NIGGA",
    "# {mention} IS A PEDOPHILE",
    "# LOOK AT THIS LOSER {mention} ",
    "# {mention} YOU'RE A FAGGOT",  
    "# {mention} UR MY FUCKING BITCH",
    "# {mention} FAGGOT ASS NIGGA",
    "# {mention} RETARDED ASS NIGGA",
    "# {mention} UR WEAK UR TRASH UR MY SON",
    "# {mention} SHUT THE FUCK UP RETARD UR SLOW AS FUCK",
    "# {mention} DEADASS UR SLOW UR MY SON",
    "# {mention} UR A FUCKING LITTLE RETARD AND I WILL CATCH YOU IN YOUR DREAMS",
    "# {mention} YOU CANT DO ANYTHING WITHOUT FAILING",
    "# {mention} UR DRUGGEED NIGGA UR HORRIBLE AS FUCK FAGGOT ASS NIGGA",
    "# {mention} UR A UGLY ASS LOSER CORNY FAGGOT NIGGA FAGGOT UR STUPID AS FUCK",
    "# {mention} UR MY FUCKING JR",
    "# {mention} I OWN YOU SON",
    "# {mention} YOU LIKE TOUCHING MINORS DONT YOU?",
    "# {mention} MORON ASS NIGGA",
    "# {mention} SLUTTY LITTLE NIGGA",
    "# {mention} UR LAME",
    "# {mention} UR A PEDOPHILE :rofl:"
]

class Automation(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.react_targets = {}
        self.antigc_enabled = False
        self.antiafk_enabled = False
        self.afk_responses = {}
        self.gc_whitelist = set()
        self.autobeef_active = {}
        self.beef_lines = [
            "stfu cuck",
            "# YOURE MY JR",
            "ur slow nigga",
            "your a fucking moron",
            "frail ass bitch",
            "you are ugly as fuck", 
            "your a loner",
            "ur a thot",
            "ur a faggot",
            "fat nigga",
            "# i run you",
            "fucking dumbass",
            "tranny ass whore",
            "little ass loser fuck nigga",
            "soft little retarded fuck",
            "# on god slash ur wrists ur a worthless nobody",
            "sadly i will gogue ur fucking eyes out and stab ur gums pussy retarded fucking faggot",
            "nerd ass little faggot",
            "ur mentally isolated"
        ]
        super().__init__()
        
    @commands.command(aliases=["react", "skull", "ar", "areact"])
    async def autoreact(self, ctx, target: str = None, *emojis):
        """Autoreact with multiple emojis. Usage: !autoreact @user emoji1 emoji2 emoji3"""
        
        if target and target.lower() == "off":
            self.react_targets.clear()
            await ctx.send("Autoreact turned off for all users")
            return
        
        if not target:
            user = ctx.author
        else:
            try:
                user = await commands.UserConverter().convert(ctx, target)
            except Exception:
                await ctx.send("Invalid user")
                return
        
        if user.id in self.react_targets:
            del self.react_targets[user.id]
        else:
            # If no emojis provided, use default
            if not emojis:
                emojis = ["☠️"]
            
            # Validate all emojis
            valid_emojis = []
            for emoji in emojis:
                try:
                    await ctx.message.add_reaction(emoji)
                    await ctx.message.remove_reaction(emoji, ctx.me)
                    valid_emojis.append(emoji)
                except Exception as exc:
                    pass  # Skip invalid emojis
            
            # Only save if we have valid emojis
            if valid_emojis:
                self.react_targets[user.id] = valid_emojis
                emoji_str = " ".join(valid_emojis)
            else:
                await ctx.send("No valid emojis provided")

    @commands.command()
    async def pack(self, ctx, user: discord.User = None):
        if not user:
            await ctx.send("```Usage: .pack @user```")
            return

        for line in packs:
            await ctx.send(line.replace("{mention}", user.mention))

    @commands.command(aliases=["antigc"])
    async def antigrouptrap(self, ctx):
        """Toggle anti-group chat protection"""
        self.antigc_enabled = not self.antigc_enabled
        status = "enabled" if self.antigc_enabled else "disabled"
    
    @commands.command(aliases=["gcwl", "gcallow"])
    async def gcwhitelist(self, ctx, target: str = None):
        """Add/remove users from GC whitelist or view the list"""
        if not target:
            if not self.gc_whitelist:
                await ctx.reply("```📋 GC Whitelist is empty.```")
                return
            
            whitelist_users = []
            for user_id in self.gc_whitelist:
                try:
                    user = await self.bot.fetch_user(user_id)
                    whitelist_users.append(f"{user.name} ({user.id})")
                except:
                    whitelist_users.append(f"Unknown User ({user_id})")
            
            await ctx.reply(f"```📋 GC Whitelist:\n" + "\n".join(whitelist_users) + "```")
            return
        
        if target.lower() == "clear":
            self.gc_whitelist.clear()
            await ctx.reply("```✅ GC whitelist cleared.```")
            return
        
        try:
            user = await commands.UserConverter().convert(ctx, target)
        except Exception:
            await ctx.reply("```❌ Invalid user.```")
            return
        
        if user.id in self.gc_whitelist:
            self.gc_whitelist.remove(user.id)
            await ctx.reply(f"```❌ Removed {user.name} from GC whitelist.```")
        else:
            self.gc_whitelist.add(user.id)
            await ctx.reply(f"```✅ Added {user.name} to GC whitelist.```")
    
    @commands.Cog.listener()
    async def on_group_join(self, channel):
        """Triggered when bot user is added to a group DM"""
        if not self.antigc_enabled:
            return
        
        if channel.owner and channel.owner.id in self.gc_whitelist:
            logging.info(f"Group owner {channel.owner.name} is whitelisted, allowing GC")
            return
        
        try:
            await channel.send(f"<@{channel.owner.id}> you can't trap a fucking god")
            logging.info("Sent message to group")
            
            await channel.edit(name="zero runs you")
            logging.info("Changed group name")
            
            if channel.owner:
                try:
                    route = discord.http.Route("DELETE", f"/users/@me/relationships/{channel.owner.id}")
                    await self.bot.http.request(route)
                    logging.info(f"Unfriended user {channel.owner.id} ({channel.owner.name}) for adding to GC")
                except Exception as e:
                    logging.error(f"Error unfriending group owner: {e}")
            
            try:
                route = discord.http.Route("DELETE", f"/channels/{channel.id}?silent=true")
                await self.bot.http.request(route)
                logging.info(f"Silently left group chat: {channel.id}")
            except Exception as e:
                logging.error(f"Error silently leaving group: {e}")
                await channel.leave()
            
        except Exception as e:
            logging.error(f"Error in anti-GC handler: {e}")
    
    @commands.Cog.listener()
    async def on_private_channel_create(self, channel):
        """Alternative listener - triggers when any private channel is created"""
        if isinstance(channel, discord.GroupChannel) and self.antigc_enabled:
            logging.info(f"Group channel created: {channel.id}")
            await self.on_group_join(channel)

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        # === AUTOREACT ===
        if message.author.id in self.react_targets:
            emojis = self.react_targets[message.author.id]
            
            # Support both single emoji (string) and multiple emojis (list)
            if isinstance(emojis, str):
                emojis = [emojis]
            
            for emoji in emojis:
                try:
                    await message.add_reaction(emoji)
                except Exception as exc:
                    print(f"[DEBUG] Failed autoreact to {message.author} ({message.author.id}) with {emoji}: {exc}")

        # === ANTI-AFK ===
        if message.author.bot:
            return
        
        if not self.antiafk_enabled:
            return

        content = message.content.strip()

        if message.mentions and self.bot.user in message.mentions:
            has_afk = re.search(r"\bafk\b", content, re.IGNORECASE)
            has_check = re.search(r"\bcheck\b", content, re.IGNORECASE)
            has_say = re.search(r"\bsay\b", content, re.IGNORECASE)
            has_age = re.search(r"\b\d+\b", content)
            
            if has_afk and has_check and has_say and has_age:
                try:
                    sent = await message.reply("you're actually trying to get me terminated?")
                    self.afk_responses[message.id] = sent.id
                except Exception as e:
                    print(f"[AntiAFK Safety Error] {e}")
                return

            if re.search(r"\bafk\b", content, re.IGNORECASE):
                try:
                    match = re.search(r"(?i)say\s+(.+)", content)
                    if match:
                        response = match.group(1).strip()
                    else:
                        response = "wyd??"

                    if response:
                        sent = await message.reply(response)
                        self.afk_responses[message.id] = sent.id
                except Exception as e:
                    print(f"[AntiAFK Error] {e}")

    @commands.Cog.listener()
    async def on_message_delete(self, message: discord.Message):
        """Delete response when trigger message is deleted"""
        if message.id in self.afk_responses:
            try:
                channel = message.channel
                response_id = self.afk_responses.pop(message.id)
                response_msg = await channel.fetch_message(response_id)
                await response_msg.delete()
            except Exception:
                pass

    @commands.Cog.listener()
    async def on_message_edit(self, before: discord.Message, after: discord.Message):
        """Handle when the trigger message is edited"""
        if after.author.bot:
            return

        content = after.content.strip()
        
        if after.mentions and self.bot.user in after.mentions:
            has_afk = re.search(r"\bafk\b", content, re.IGNORECASE)
            has_check = re.search(r"\bcheck\b", content, re.IGNORECASE)
            has_say = re.search(r"\bsay\b", content, re.IGNORECASE)
            has_age = re.search(r"\s\d+\s|\s\d+$|^\d+\s", content)
            
            if has_afk and has_check and has_say and has_age:
                try:
                    if after.id in self.afk_responses:
                        try:
                            response_id = self.afk_responses.pop(after.id)
                            response_msg = await after.channel.fetch_message(response_id)
                            await response_msg.delete()
                        except:
                            pass
                    
                    sent = await after.reply("you're actually trying to get me terminated?")
                    self.afk_responses[after.id] = sent.id
                except Exception as e:
                    print(f"[AntiAFK Edit Safety Error] {e}")
                return
        
        if before.id not in self.afk_responses:
            return

        try:
            channel = after.channel
            response_id = self.afk_responses.get(before.id)
            response_msg = await channel.fetch_message(response_id)

            has_afk = re.search(r"\bafk\b", content, re.IGNORECASE)
            mentions_you = after.mentions and self.bot.user in after.mentions

            if not (has_afk and mentions_you):
                await response_msg.delete()
                self.afk_responses.pop(before.id, None)
                return

            match = re.search(r"(?i)say\s+(.+)", content)
            if match:
                new_response = match.group(1).strip()
            else:
                new_response = "wyd??"

            if response_msg.content != new_response:
                await response_msg.edit(content=new_response)

        except discord.NotFound:
            self.afk_responses.pop(before.id, None)
        except Exception as e:
            print(f"[AntiAFK Edit Error] {e}")

    @commands.command(name="leavegc", usage="<channel_id>", description="Leaves a group DM by its ID.")
    async def leavegc(self, ctx, channel_id: int):
        try:
            channel = self.bot.get_channel(channel_id)
            if not channel:
                channel = await self.bot.fetch_channel(channel_id)

            if isinstance(channel, discord.GroupChannel):
                await channel.leave()
            else:
                await ctx.send(f"❌ Channel `{channel_id}` is not a group DM.")
        except discord.errors.Forbidden:
            await ctx.send(f"❌ Cannot leave channel `{channel_id}`. Missing permissions.")
        except discord.errors.NotFound:
            await ctx.send(f"❌ Channel `{channel_id}` not found.")
        except Exception as e:
            await ctx.send(f"❌ Error leaving channel `{channel_id}`: {str(e)}")

    @commands.command(name="leavegcs", description="Leaves all group DMs.")
    async def leavegcs(self, ctx):
        try:
            group_channels = [c for c in self.bot.private_channels if isinstance(c, discord.GroupChannel)]
            if not group_channels:
                await ctx.send("⚠️ No group DMs found.")
                return

            for channel in group_channels:
                try:
                    await channel.leave()
                    await asyncio.sleep(1)
                except Exception as e:
                    await ctx.send(f"❌ Failed to leave `{channel.id}`: {str(e)}")

        except Exception as e:
            await ctx.send(f"❌ Error leaving group DMs: {str(e)}")

    @commands.command(name="autobeef", aliases=["ab"])
    async def autobeef(self, ctx, channel_id: int = None):
        """
        Toggle autobeef - keeps sending beef lines.
        Usage: .autobeef [channel_id]
        If no channel_id is provided, beefs in the current channel.
        """
        try:
            # Determine target channel
            target_channel = None
            if channel_id:
                target_channel = self.bot.get_channel(channel_id)
                if not target_channel:
                    await ctx.send("```Invalid channel ID or I can't access that channel.```")
                    return
            else:
                target_channel = ctx.channel

            cid = target_channel.id

            # Toggle autobeef
            if self.autobeef_active.get(cid):
                self.autobeef_active[cid] = False
                return
            self.autobeef_active[cid] = True

            while self.autobeef_active.get(cid, False):
                try:
                    beef = random.choice(self.beef_lines)
                    await target_channel.send(beef)
                    await asyncio.sleep(0.5)
                except Exception:
                    self.autobeef_active[cid] = False
                    break

        except Exception as e:
            await ctx.send(f"```✗ Error: {str(e)}```")

async def setup(bot):
    await bot.add_cog(Automation(bot))
