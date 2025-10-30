# cogs/utility.py
import asyncio
from discord.ext import commands
import discord
import re
import requests

class Utility(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # --------------------
    # Spam command
    # --------------------
    @commands.command()
    async def spam(self, ctx, count: int, *, text: str):
        # Safety caps
        if count <= 0:
            return await ctx.send("Count must be a positive integer.")
        max_count = 50
        if count > max_count:
            await ctx.send(f"Count capped to {max_count}.")
            count = max_count

        # Small delay between messages to avoid rate-limits
        delay = 0.0000001  # seconds; increase if you hit rate limits

        sent = 0
        for _ in range(count):
            try:
                await ctx.send(text)
                sent += 1
            except discord.HTTPException:
                # If Discord returns an error, wait a bit and continue
                await asyncio.sleep(1.5)
            await asyncio.sleep(delay)

    # --------------------
    # Purge (own messages only)
    # --------------------
    @commands.command()
    async def purge(self, ctx, amount: int = 100):
        """Purge your messages using threads for faster deletion"""
        if amount <= 0:
            return await ctx.send("Amount must be a positive integer.")
        
        try:
            # Collect messages to delete
            messages_to_delete = []
            async for message in ctx.channel.history(limit=None):
                if len(messages_to_delete) >= amount:
                    break
                if message.author.id == self.bot.user.id:
                    messages_to_delete.append(message)
            
            if not messages_to_delete:
                notice = await ctx.send("No messages to delete.")
                await asyncio.sleep(2)
                await notice.delete()
                return
            
            # Split messages among threads
            num_threads = 5
            messages_per_thread = len(messages_to_delete) // num_threads
            remainder = len(messages_to_delete) % num_threads
            
            # Create chunks for each thread
            chunks = []
            start = 0
            for i in range(num_threads):
                # Distribute remainder across first threads
                chunk_size = messages_per_thread + (1 if i < remainder else 0)
                if chunk_size > 0:
                    chunks.append(messages_to_delete[start:start + chunk_size])
                    start += chunk_size
            
            # Delete messages using threads
            deleted_count = 0
            tasks = []
            for chunk in chunks:
                task = asyncio.create_task(self.delete_message_chunk(chunk))
                tasks.append(task)
            
            # Wait for all threads to complete
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Count successful deletions
            for result in results:
                if isinstance(result, int):
                    deleted_count += result
            
            # Feedback
            try:
                notice = await ctx.send(f"Deleted {deleted_count} of your messages in this channel.")
                await asyncio.sleep(4)
                await notice.delete()
            except Exception:
                pass
                
        except Exception as e:
            await ctx.send(f"Purging failed: `{type(e).__name__}: {e}`")
    
    async def delete_message_chunk(self, messages):
        """Delete a chunk of messages (for threading)"""
        deleted = 0
        for message in messages:
            try:
                await message.delete()
                deleted += 1
            except discord.NotFound:
                pass
            except discord.Forbidden:
                pass
            except discord.HTTPException:
                await asyncio.sleep(0.5)
                continue
        return deleted
        
    @commands.command()
    async def stream(self, ctx, *, name: str = None):
        """
        Set your presence to Streaming.
        Usage: .stream <title>
        """
        if not name:
            await ctx.send("```Usage: .stream <title>```")
            return

        activity = discord.Streaming(
            name=name,
            url="https://twitch.tv/bombinghoes"  # Can be any Twitch URL
        )
        await self.bot.change_presence(activity=activity)
    def extract_webhook_info(self, webhook_url):
        """Extract webhook ID and token from URL"""
        pattern = r'discord(?:app)?\.com/api/webhooks/(\d+)/([A-Za-z0-9_-]+)'
        match = re.search(pattern, webhook_url)
        if match:
            return match.group(1), match.group(2)
        return None, None
    
    @commands.command(name='delwebhook', aliases=['deletewebhook', 'delwh'])
    async def delete_webhook(self, ctx, webhook_url: str = None):
        """Delete a webhook using its URL"""
        try:
            # Delete command message
            await ctx.message.delete()
            
            if not webhook_url:
                return
            
            # Extract webhook ID and token from URL
            webhook_id, webhook_token = self.extract_webhook_info(webhook_url)
            
            if not webhook_id or not webhook_token:
                msg = await ctx.send('✗ Invalid webhook URL')
                await msg.delete(delay=2)
                return
            
            # Delete webhook using requests
            url = f'https://discord.com/api/v10/webhooks/{webhook_id}/{webhook_token}'
            response = requests.delete(url)
            
            if response.status_code == 204:
                # Success - webhook deleted
                msg = await ctx.send('✓ Webhook deleted successfully')
                await msg.delete(delay=2)
            elif response.status_code == 404:
                msg = await ctx.send('✗ Webhook not found or already deleted')
                await msg.delete(delay=2)
            elif response.status_code == 401:
                msg = await ctx.send('✗ Unauthorized - invalid webhook token')
                await msg.delete(delay=2)
            else:
                msg = await ctx.send(f'✗ Failed to delete webhook: {response.status_code}')
                await msg.delete(delay=2)
                
        except Exception as e:
            msg = await ctx.send(f'✗ Error: {str(e)}')
            await msg.delete(delay=2)
    
    @commands.command()
    async def stopstream(self, ctx):
        await self.bot.change_presence(activity=None)

async def setup(bot):
    await bot.add_cog(Utility(bot))
