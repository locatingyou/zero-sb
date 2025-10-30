import discord
from discord.ext import commands
import asyncio
import sys
import traceback
import os

# Read tokens from tokens.txt
TOKENS = []
try:
    with open("tokens.txt", "r", encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line:
                continue
            # If the line is in the format email:password:token, take the last field
            if ":" in line:
                token_candidate = line.split(":")[-1].strip()
            else:
                token_candidate = line
            if token_candidate:
                TOKENS.append(token_candidate)
except FileNotFoundError:
    print("[x] tokens.txt not found. Exiting.")
    sys.exit(1)

OWNER_ID = 1423011606782021763

def create_bot(token):
    bot = commands.Bot(command_prefix="x", self_bot=True, help_command=None)

    # Bypass self-bot command processing restrictions
    bot._skip_check = lambda x, y: False
    bot.extra_events['on_message'] = []

    # Restrict commands to OWNER_ID
    @bot.check
    async def globally_block_others(ctx):
        return ctx.author.id == OWNER_ID

    async def load_cogs():
        cogs_folder = "cogs"
        for filename in os.listdir(cogs_folder):
            if filename.endswith(".py") and not filename.startswith("__"):
                cog_name = f"{cogs_folder}.{filename[:-3]}"  # Remove .py
                try:
                    await bot.load_extension(cog_name)
                    print(f"[+] Loaded {cog_name} for {bot.user}")
                except Exception as e:
                    print(f"[x] Failed to load {cog_name} for {bot.user}: {e}")

    @bot.event
    async def on_ready():
        print(f"✅ Logged in as {bot.user} ({bot.user.id})")
        await load_cogs()

    @bot.event
    async def on_error(event, *args, **kwargs):
        print(f"[x] Error in event {event}:")
        traceback.print_exc()
    
    @bot.command(name="help", aliases=["h", "cmds", "commands", "menu"])
    async def help_command(ctx, page: int = 1):
        try:
            # --- Load bot commands dynamically ---
            bot_commands = sorted([cmd.name for cmd in bot.commands if cmd.name != "help"])
            
            # --- Split into pages (30 commands per page) ---
            page_size = 30
            total_pages = (len(bot_commands) + page_size - 1) // page_size
            
            # Validate page number
            if page < 1 or page > total_pages:
                await ctx.send(f"```❌ Page {page} not found. Use pages 1-{total_pages}```", delete_after=5)
                return
            
            # Get commands for this page
            start_idx = (page - 1) * page_size
            end_idx = start_idx + page_size
            page_commands = bot_commands[start_idx:end_idx]
            
            # --- Format into numbered two-column layout ---
            col1, col2 = [], []
            for i, cmd in enumerate(page_commands, start_idx + 1):
                entry = f"[{i:02d}] {cmd}"
                if (i - start_idx - 1) % 2 == 0:
                    col1.append(entry)
                else:
                    col2.append(entry)
            
            # Pad shorter column
            while len(col1) > len(col2):
                col2.append("")
            
            lines = [f"{l:<20} │ {r}" for l, r in zip(col1, col2)]
            
            # --- Build final text ---
            header = """```js
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢀⣤⣤⣤⣤⣀⣀⠀⢀⣀⣠⣤⣤⣤⣤⡀
⠈⢁⠤⣶⣶⡄⡤⠀⠀⡔⡴⣶⣶⢄⠈⠁
⠀⠀⠉⠉⠉⠉⠀⠀⠀⠀⠉⠉⠉⠁⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠄⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣀⡤⠂⡜⠀⠀
⠀⠀⠀⠈⠋⠉⠉⠉⠉⠉⠀⠀⠀⠃⠀
``````\n<> = required  [] = optional\n[zero sb]\n``````js\n"""
            
            
            footer = f"\n``````js\n          Creator - @midzex           \n```"
            
            help_text = header + "\n".join(lines) + footer
            await ctx.send(help_text)
        
        except Exception as e:
            msg = await ctx.send(f"❌ Critical error: {str(e)[:80]}")
            await asyncio.sleep(10)
            await msg.delete()

    return bot

async def start_bot(token, index):
    print(f"[~] Attempting to start bot {index + 1} with token ending in ...{token[-6:]}")
    bot = create_bot(token)
    try:
        await bot.start(token, reconnect=True)
    except discord.errors.LoginFailure:
        print(f"[x] Invalid token for bot {index + 1}: {token[:25]}...")
    except discord.errors.HTTPException as e:
        print(f"[x] HTTP error for bot {index + 1}: {e}")
    except Exception as e:
        print(f"[x] Unexpected error for bot {index + 1} ({token[:25]}...): {e}")
        traceback.print_exc()
    finally:
        print(f"[~] Bot {index + 1} task ended for token ending in ...{token[-6:]}")
        await bot.close()  # Ensure bot is properly closed

async def run_all():
    tasks = []
    for index, token in enumerate(TOKENS):
        print(f"[~] Scheduling bot {index + 1} with token ending in ...{token[-6:]}")
        tasks.append(asyncio.create_task(start_bot(token, index)))
        # Stagger bot startups to avoid rate-limiting
        await asyncio.sleep(2)  # 2-second delay between starting bots

    # Wait for all tasks, allowing exceptions to be caught without stopping others
    results = await asyncio.gather(*tasks, return_exceptions=True)
    for i, result in enumerate(results):
        if isinstance(result, Exception):
            print(f"[x] Bot {i + 1} failed with exception: {result}")

    # Keep the main process alive for Pterodactyl
    print("[~] All bots started. Keeping process alive...")
    while True:
        await asyncio.sleep(60)

if __name__ == "__main__":
    try:
        if not TOKENS:
            print("[x] No tokens found in tokens.txt. Exiting.")
            sys.exit(1)
        print(f"[~] Found {len(TOKENS)} tokens. Starting bots...")
        asyncio.run(run_all())
    except KeyboardInterrupt:
        print("[~] Shutting down...")
    except Exception as e:
        print(f"[x] Fatal error: {e}")
        traceback.print_exc()
        sys.exit(1)
