# cogs/general.py
import discord
from discord.ext import commands
from datetime import datetime
import time
import aiohttp

class General(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.start_time = time.time()

    @commands.command(name="avatar", usage="[user]", description="Shows a user's avatar URL.")
    async def avatar(self, ctx, user: discord.User = None):
        user = user or ctx.author
        try:
            avatar_url = user.display_avatar.url
            await ctx.reply(f"{avatar_url}")
        except Exception as e:
            await ctx.reply(f"❌ Error fetching avatar: {str(e)}")

    @commands.command(name='banner', aliases=['userbanner', 'ub'])
    async def banner(self, ctx, user: discord.User = None):
        """Get a user's banner URL
        
        Usage:
            banner - Shows your banner URL
            banner @user - Shows mentioned user's banner URL
            banner <user_id> - Shows user's banner URL by ID
        """
        # Default to command author if no user specified
        target = user or ctx.author
        
        try:
            # Fetch full user data to get banner info
            fetched_user = await self.bot.fetch_user(target.id)
            
            if fetched_user.banner:
                # Get banner URL in highest quality
                banner_url = fetched_user.banner.replace(format='png', size=4096).url
                await ctx.reply(banner_url)
            else:
                await ctx.reply(f"`{fetched_user.name}` doesn't have a banner.", delete_after=5)
                
        except discord.NotFound:
            await ctx.send("User not found.", delete_after=5)
        except discord.HTTPException as e:
            await ctx.send(f"An error occurred: {e}", delete_after=5)

    @commands.command(name='ping')
    async def ping(self, ctx):
        """Check the bot's latency"""
        await ctx.message.delete()
        # Calculate WebSocket latency
        ws_latency = round(self.bot.latency * 1000, 2)
        
        # Send ping result instantly
        await ctx.send(f"```js\nPing: {ws_latency}ms```")

    @commands.command(name="uptime")
    async def uptime(self, ctx):
        current_time = time.time()
        difference = int(round(current_time - self.start_time))
        days, remainder = divmod(difference, 86400)
        hours, remainder = divmod(remainder, 3600)
        minutes, seconds = divmod(remainder, 60)

        uptime_str = f"{days} day{'s' if days != 1 else ''}, " \
                     f"{hours} hour{'s' if hours != 1 else ''}, " \
                     f"{minutes} minute{'s' if minutes != 1 else ''} and " \
                     f"{seconds} second{'s' if seconds != 1 else ''}"

        ping = round(self.bot.latency * 1000, 2)

        msg = f"```js\n[zero sb]\nUptime: {uptime_str}\nPing: {ping}ms```"
        await ctx.send(msg)

    @commands.command(name='profile', aliases=['userprofile', 'up'])
    async def profile(self, ctx, user: discord.User = None):
        """Get a user's profile information
        
        Usage:
            profile - Shows your profile info
            profile @user - Shows mentioned user's profile info
            profile <user_id> - Shows user's profile info by ID
        """
        # Default to command author if no user specified
        target = user or ctx.author
        
        try:
            # Fetch user info
            fetched_user = await self.bot.fetch_user(target.id)
            
            # Get username
            username = fetched_user.name
            
            # Get account creation timestamp formatted
            created_at = fetched_user.created_at
            
            # Add ordinal suffix (st, nd, rd, th)
            day = created_at.day
            if 4 <= day <= 20 or 24 <= day <= 30:
                suffix = "th"
            else:
                suffix = ["st", "nd", "rd"][day % 10 - 1]
            
            joined_discord = created_at.strftime(f"%B {day}{suffix} %Y")
            
            # Check Nitro status using dcdn API
            has_nitro = False
            try:
                async with aiohttp.ClientSession() as session:
                    # Fetch profile data from dcdn
                    profile_url = f"http://dcdn.dstn.to/profile/{target.id}"
                    async with session.get(profile_url) as resp:
                        if resp.status == 200:
                            profile_data = await resp.json()
                            # Check if user has Nitro based on profile data
                            has_nitro = profile_data.get('premium_type') is not None and profile_data.get('premium_type') > 0
            except:
                # Fallback to checking banner
                has_nitro = fetched_user.banner is not None
            
            # Format output
            output = f"```js\n"
            output += f"Username: {username}\n"
            output += f"Joined Discord At: {joined_discord}\n"
            output += f"Has Nitro: {has_nitro}\n"
            output += f"```"
            
            await ctx.send(output)
                
        except discord.NotFound:
            await ctx.send("User not found or you don't share a mutual server with them.", delete_after=5)
        except discord.HTTPException as e:
            await ctx.send(f"An error occurred: {e}", delete_after=5)

    @commands.command(name='block')
    async def block_user(self, ctx, user: discord.User):
        """Block a user
        
        Usage:
            block @user - Blocks the mentioned user
            block <user_id> - Blocks user by ID
        """
        if not user:
            await ctx.send("Please specify a user to block.")
            return
        
        try:
            await user.block()
            await ctx.send(f"✅ Blocked `{user.name}`")
        except discord.Forbidden:
            await ctx.send("❌ Not allowed to block this user.", delete_after=5)
        except discord.HTTPException as e:
            await ctx.send(f"❌ Failed to block user: {e}", delete_after=5)
    
    @commands.command(name='unblock')
    async def unblock_user(self, ctx, user: discord.User):
        """Unblock a user
        
        Usage:
            unblock @user - Unblocks the mentioned user
            unblock <user_id> - Unblocks user by ID
        """
        if not user:
            await ctx.send("Please specify a user to unblock.")
            return
        
        try:
            await user.unblock()
            await ctx.send(f"✅ Unblocked `{user.name}`")
        except discord.Forbidden:
            await ctx.send("❌ Not allowed to unblock this user.", delete_after=5)
        except discord.HTTPException as e:
            await ctx.send(f"❌ Failed to unblock user: {e}", delete_after=5)

    @commands.command()
    async def lookup(self, ctx, user: discord.User = None):
        """
        Lookup user information including phone, email, and verification status.
        Usage: !lookup [@user] or !lookup (for your own info)
        """
        # If no user is specified, use the command author
        target = user or ctx.author
        
        # Build the information string
        info = f"User Information: {target.name}\n"
        info += f"Username: {target}\n"
        info += f"ID: {target.id}\n"
        info += f"Bot Account: {'Yes' if target.bot else 'No'}\n"
        info += f"Account Created: {discord.utils.format_dt(target.created_at, style='F')}\n"
        
        # Send as a code block
        await ctx.send(f"```js\n{info}```")

async def setup(bot):
    await bot.add_cog(General(bot))
