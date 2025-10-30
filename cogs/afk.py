import discord
from discord.ext import commands

class SleepModule(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.sleep_mode = False
        self.responded_users = set()  # Track who we've already responded to
    
    @commands.command(name='sleep')
    async def toggle_sleep(self, ctx):
        """Toggle sleep mode on/off"""
        self.sleep_mode = not self.sleep_mode
        self.responded_users.clear()  # Clear responded users when toggling
        
        status = "enabled" if self.sleep_mode else "disabled"
        await ctx.send(f"Sleep mode {status}.")
    
    @commands.Cog.listener()
    async def on_message(self, message):
        # Ignore messages from self
        if message.author.id == self.bot.user.id:
            return
        
        # Only respond to DMs when sleep mode is on
        if not self.sleep_mode:
            return
        
        # Check if it's a DM (not in a guild)
        if message.guild is not None:
            return
        
        # Don't respond to the same user multiple times
        if message.author.id in self.responded_users:
            return
        
        # Send the sleep response
        try:
            await message.reply(
                "you messaged me whilst im asleep, ill get back to you in the morning\n\n"
                "This VPS is provided by: [Skylink Hosting](https://skylinkhosting.com/)"
            )
            self.responded_users.add(message.author.id)
        except discord.HTTPException as e:
            print(f"Failed to send sleep response: {e}")

async def setup(bot):
    await bot.add_cog(SleepModule(bot))