import discord
from discord.ext import commands
import traceback

# Global list of all running bots
all_bots = []

class VoiceManager(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        all_bots.append(bot)  # register each bot here
        self.voice_clients = {}  # guild_id -> VoiceClient

    @commands.command()
    async def jvc(self, ctx, channel_id: int = None):
        """
        Make all tokens join a voice channel.
        Usage: .jvc <channel_id>
        """
        if not channel_id:
            return await ctx.send("```Usage: .jvc <channel_id>```")

        # Try to fetch the channel
        channel = self.bot.get_channel(channel_id)
        if not isinstance(channel, discord.VoiceChannel):
            return await ctx.send("```❌ Invalid channel ID or not a voice channel.```")

        # Connect each bot to the channel
        for bot in list(all_bots):  # copy so we don't mutate during loop
            try:
                cog = bot.get_cog("VoiceManager")

                # Disconnect existing VC cleanly before reconnecting
                if channel.guild.id in cog.voice_clients:
                    old_vc = cog.voice_clients[channel.guild.id]
                    if old_vc and old_vc.is_connected():
                        await old_vc.disconnect(force=True)
                        print(f"[~] {bot.user} disconnected from previous VC in {channel.guild.name}")

                vc = await channel.connect(reconnect=True)
                cog.voice_clients[channel.guild.id] = vc
                print(f"[+] {bot.user} joined {channel} (ID: {channel.id})")
            except Exception as e:
                print(f"[x] {bot.user} failed to join VC {channel.name} (ID: {channel.id}): {e}")
                traceback.print_exc()

        await ctx.send(f"```✅ All accounts attempted to join VC {channel.name}```")

    @commands.command()
    async def lvc(self, ctx):
        """
        Make all tokens leave their voice channel.
        """
        for bot in list(all_bots):
            cog = bot.get_cog("VoiceManager")
            for guild_id, vc in list(cog.voice_clients.items()):
                try:
                    if vc and vc.is_connected():
                        await vc.disconnect(force=True)
                        print(f"[-] {bot.user} left VC in {vc.guild.name}")
                except Exception as e:
                    print(f"[x] {bot.user} failed to leave VC: {e}")
            cog.voice_clients.clear()

        await ctx.send("```✅ All accounts left VC```")

    @commands.command()
    async def mute(self, ctx, toggle: str = None):
        """
        Toggle mute status for all bots in voice channels.
        Usage: .mute [on|off]
        If no argument is provided, toggles the current mute state.
        """
        action = toggle.lower() if toggle else None
        if action and action not in ["on", "off"]:
            return await ctx.send("```Usage: .mute [on|off]```")

        results = []
        for bot in list(all_bots):
            cog = bot.get_cog("VoiceManager")
            for guild_id, vc in list(cog.voice_clients.items()):
                try:
                    if not vc or not vc.is_connected():
                        results.append(f"[x] {bot.user} not connected to a voice channel in {vc.guild.name}")
                        continue

                    # Get current mute state
                    current_mute = vc.is_muted()
                    # Determine new mute state: explicit on/off or toggle
                    new_mute = not current_mute if action is None else action == "on"

                    if new_mute != current_mute:
                        await bot.http.edit_voice_state(guild_id, vc.channel.id, {"mute": new_mute})
                        results.append(f"[~] {bot.user} {'muted' if new_mute else 'unmuted'} in {vc.guild.name}")
                    else:
                        results.append(f"[~] {bot.user} already {'muted' if current_mute else 'unmuted'} in {vc.guild.name}")
                except Exception as e:
                    results.append(f"[x] {bot.user} failed to change mute state in {vc.guild.name}: {e}")
                    traceback.print_exc()

        # Send results to the user
        if results:
            await ctx.send(f"```Results:\n" + "\n".join(results) + f"\n✅ All accounts {action if action else 'toggled mute state'}```")
        else:
            await ctx.send("```No bots are currently in voice channels```")

async def setup(bot):
    await bot.add_cog(VoiceManager(bot))
