import discord
from discord.ext import commands
from datetime import datetime

class Time(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        super().__init__()

    # ===== TIME COMMAND =====
    @commands.command(aliases=["clock"])
    async def time(self, ctx):
        """Show current time"""
        await ctx.message.delete()
        
        current_time = datetime.now().strftime("%I:%M%p")
        await ctx.send(f"```js\n⏰ Your time is: {current_time}```")

async def setup(bot):
    await bot.add_cog(Time(bot))
