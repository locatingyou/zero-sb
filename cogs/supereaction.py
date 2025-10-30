import discord
from discord.ext import commands
import asyncio
import re

class SuperReact(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Temp memory storage (resets when restarted)
        self.config_cache = {"enabled": False, "targets": {}}

    def extract_user_id(self, user_input: str):
        """Extract user ID from mention or raw ID"""
        match = re.match(r"<@!?(\d+)>", user_input)
        if match:
            return match.group(1)
        elif user_input.isdigit():
            return user_input
        return None

    @commands.command(name="sreact")
    async def sreact(self, ctx, *, args=""):
        """Start super reacting to a user"""
        parts = args.strip().split()
        if len(parts) < 2:
            await ctx.reply("Usage: `.sreact [userID or @mention] [emoji1 emoji2 ...]`")
            return

        user_input = parts[0]
        emojis = parts[1:]
        user_id = self.extract_user_id(user_input)
        if not user_id:
            await ctx.reply("Invalid user ID or mention.")
            return

        self.config_cache["targets"][user_id] = emojis
        self.config_cache["enabled"] = True

        await ctx.reply(f"Started **super reacting** to <@{user_id}> with {' '.join(emojis)}")

    @commands.command(name="sstopreact")
    async def sstopreact(self, ctx, *, user_input=""):
        """Stop super reacting to a user"""
        user_id = self.extract_user_id(user_input)
        if not user_id:
            await ctx.reply("Usage: `.sstopreact [userID or @mention]`")
            return

        if user_id not in self.config_cache["targets"]:
            await ctx.reply("That user is not being super reacted to.")
            return

        del self.config_cache["targets"][user_id]
        if not self.config_cache["targets"]:
            self.config_cache["enabled"] = False

        await ctx.reply(f"Stopped super reacting to <@{user_id}>")

    @commands.command(name="sclear")
    async def sclear(self, ctx):
        """Clear all active super reactions"""
        self.config_cache = {"enabled": False, "targets": {}}
        await ctx.reply("All super reactions cleared.")

    @commands.command(name="srlist")
    async def srlist(self, ctx):
        """List all active super reactions"""
        targets = self.config_cache.get("targets", {})
        if not targets:
            await ctx.reply("No active super reactions.")
            return

        msg = "**Current Super Reactions:**\n"
        for i, (user_id, emojis) in enumerate(targets.items(), 1):
            user = self.bot.get_user(int(user_id))
            username = user.name if user else f"Unknown ({user_id})"
            msg += f"`{i}` | **{username}** → {' '.join(emojis)}\n"
        await ctx.reply(msg)

    @commands.command(name="srstop")
    async def srstop(self, ctx, *, reaction_id=""):
        """Stop a specific super reaction by ID"""
        if not reaction_id.isdigit():
            await ctx.reply("Usage: `.srstop [reactionID]`")
            return

        targets = list(self.config_cache.get("targets", {}).items())
        idx = int(reaction_id) - 1
        if idx < 0 or idx >= len(targets):
            await ctx.reply(f"Invalid reaction ID. Available IDs: 1-{len(targets)}")
            return

        user_id = targets[idx][0]
        del self.config_cache["targets"][user_id]
        if not self.config_cache["targets"]:
            self.config_cache["enabled"] = False

        await ctx.reply(f"Stopped super reaction #{reaction_id}")

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        """Automatically add super reactions"""
        if message.author.bot:
            return

        user_id = str(message.author.id)
        if not self.config_cache.get("enabled"):
            return

        emojis = self.config_cache["targets"].get(user_id)
        if not emojis:
            return

        try:
            for emoji in emojis:
                await message.add_reaction(emoji, boost=True)
                await asyncio.sleep(0.3)
        except Exception as e:
            print(f"[SuperReact] Error adding super reaction: {e}")

async def setup(bot):
    await bot.add_cog(SuperReact(bot))
