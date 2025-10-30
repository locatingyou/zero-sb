import discord
from discord.ext import commands, tasks
import aiohttp
import asyncio
import re
import logging
import json
import base64
import platform
import os

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Generate X-Super-Properties (mimics Discord client)
def get_super_properties():
    props = {
        "os": platform.system(),
        "browser": "Discord Client",
        "release_channel": "stable",
        "client_version": "1.0.9001",
        "os_version": platform.release(),
        "client_build_number": 999999,
        "client_event_source": None
    }
    return base64.b64encode(json.dumps(props, separators=(',', ':')).encode()).decode()

class Profile(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.api_url = "https://discord.com/api/v10/users/@me"
        self.super_properties = get_super_properties()
        self.status_list = []
        self.status_index = 0
        self.status_rotation.start()
        super().__init__()
        self.captcha_api_key = "03e996dcfb40e060ef2089be0f72ea50"
        logger.info("Profile cog initialized")

    async def solve_captcha(self, sitekey, rqdata, rqtoken):
        """
        Solve hCaptcha using 2Captcha service
        """
        try:
            logger.info("Starting CAPTCHA solving process...")
            logger.info(f"Sitekey: {sitekey}")
            logger.info(f"RQData: {rqdata}")
            logger.info(f"RQToken: {rqtoken}")
            
            # Submit CAPTCHA to 2Captcha (using HTTPS)
            submit_url = "https://2captcha.com/in.php"
            submit_params = {
                'key': self.captcha_api_key,
                'method': 'hcaptcha',
                'sitekey': sitekey,
                'pageurl': 'https://discord.com',
                'json': 1
            }
            
            # Add optional parameters if provided
            if rqdata:
                submit_params['data'] = rqdata
            
            # Log the full request for debugging
            logger.info(f"Submitting to 2Captcha with params: {json.dumps({k: v for k, v in submit_params.items() if k != 'key'})}")
            
            async with aiohttp.ClientSession() as session:
                # Submit the CAPTCHA
                async with session.post(submit_url, data=submit_params) as resp:
                    response_text = await resp.text()
                    logger.info(f"2Captcha response (raw): {response_text}")
                    
                    try:
                        result = json.loads(response_text)
                    except json.JSONDecodeError:
                        logger.error(f"Failed to parse JSON response: {response_text}")
                        raise Exception(f"Invalid response from 2Captcha: {response_text}")
                    
                    if result.get('status') != 1:
                        error_msg = result.get('request', 'Unknown error')
                        logger.error(f"CAPTCHA submission failed: {error_msg}")
                        
                        # Provide more helpful error messages
                        if error_msg == 'ERROR_WRONG_USER_KEY':
                            raise Exception("Invalid 2Captcha API key")
                        elif error_msg == 'ERROR_KEY_DOES_NOT_EXIST':
                            raise Exception("2Captcha API key does not exist")
                        elif error_msg == 'ERROR_ZERO_BALANCE':
                            raise Exception("2Captcha account has zero balance")
                        elif error_msg == 'ERROR_METHOD_CALL':
                            raise Exception("Invalid API method call - check if your API key supports hCaptcha")
                        else:
                            raise Exception(f"CAPTCHA submission failed: {error_msg}")
                    
                    captcha_id = result.get('request')
                    logger.info(f"CAPTCHA submitted successfully. ID: {captcha_id}")
                
                # Poll for result (using HTTPS)
                result_url = "https://2captcha.com/res.php"
                max_attempts = 60  # 60 attempts * 5 seconds = 5 minutes max
                
                for attempt in range(max_attempts):
                    await asyncio.sleep(5)  # Wait 5 seconds between checks
                    
                    result_params = {
                        'key': self.captcha_api_key,
                        'action': 'get',
                        'id': captcha_id,
                        'json': 1
                    }
                    
                    async with session.get(result_url, params=result_params) as resp:
                        result = await resp.json()
                        
                        if result.get('status') == 1:
                            captcha_solution = result.get('request')
                            logger.info("CAPTCHA solved successfully!")
                            return captcha_solution
                        elif result.get('request') == 'CAPCHA_NOT_READY':
                            logger.info(f"CAPTCHA not ready yet... (Attempt {attempt + 1}/{max_attempts})")
                            continue
                        else:
                            error_msg = result.get('request', 'Unknown error')
                            logger.error(f"CAPTCHA solving failed: {error_msg}")
                            raise Exception(f"CAPTCHA solving failed: {error_msg}")
                
                raise Exception("CAPTCHA solving timeout - took too long")
                
        except Exception as e:
            logger.error(f"Error solving CAPTCHA: {str(e)}")
            raise

    async def update_profile(self, ctx, payload, captcha_data=None):
        try:
            # Enhanced headers to mimic real Discord client
            headers = {
                "Authorization": self.bot.http.token,
                "Content-Type": "application/json",
                "User-Agent": "Discord/999999 (Windows NT 10.0; Win64; x64)",
                "X-Super-Properties": self.super_properties,
                "Origin": "https://discord.com",
                "Referer": "https://discord.com/channels/@me"
            }
            
            # Add CAPTCHA if provided
            if captcha_data:
                payload.update(captcha_data)

            safe_headers = headers.copy()
            safe_headers["Authorization"] = "[REDACTED]"
            logger.info(f"Sending PATCH request to {self.api_url}")
            logger.info(f"Headers: {json.dumps(safe_headers, indent=2)}")
            logger.info(f"Payload: {json.dumps(payload, indent=2)}")

            async with aiohttp.ClientSession() as session:
                async with session.patch(self.api_url, headers=headers, json=payload) as resp:
                    response_json = await resp.json()
                    response_text = json.dumps(response_json)
                    
                    if resp.status == 200:
                        logger.info("Profile updated successfully")
                        await ctx.send("```✅ Profile updated successfully!```")
                    elif 'captcha_key' in response_json:
                        logger.warning("CAPTCHA required")
                        # Extract CAPTCHA details
                        sitekey = response_json.get('captcha_sitekey')
                        rqdata = response_json.get('captcha_rqdata')
                        rqtoken = response_json.get('captcha_rqtoken')
                        
                        await ctx.send("```⏳ CAPTCHA required. Solving... This may take 30-60 seconds.```")
                        
                        try:
                            # Solve CAPTCHA
                            captcha_solution = await self.solve_captcha(sitekey, rqdata, rqtoken)
                            captcha_payload = {"captcha_key": captcha_solution}
                            
                            # Retry with CAPTCHA solution
                            await self.update_profile(ctx, payload, captcha_payload)
                        except Exception as captcha_error:
                            logger.error(f"CAPTCHA solving failed: {str(captcha_error)}")
                            await ctx.send(f"```❌ CAPTCHA solving failed: {str(captcha_error)}```")
                    else:
                        logger.error(f"Failed: {resp.status} - {response_text}")
                        await ctx.send(f"```❌ Failed: {resp.status} - {response_text}```")
                        
        except aiohttp.ClientError as e:
            logger.error(f"Network error: {str(e)}")
            await ctx.send(f"```❌ Network error: {str(e)}```")
        except Exception as e:
            logger.error(f"Unexpected error: {str(e)}")
            await ctx.send(f"```❌ Unexpected error: {str(e)}```")

    @commands.command()
    async def bio(self, ctx, *, new_bio: str = None):
        """Change your guild bio. Use 'none' to remove it."""
        try:
            if new_bio and new_bio.lower() == "none":
                new_bio = None
            
            await ctx.author.edit(bio=new_bio)
            
            if new_bio:
                await ctx.send(f"✅ Bio updated to: {new_bio}")
            else:
                await ctx.send("✅ Bio removed")
        except Exception as e:
            await ctx.send(f"❌ Error updating bio: {e}")

    @commands.command()
    async def checkbalance(self, ctx):
        """Check 2Captcha account balance"""
        try:
            async with aiohttp.ClientSession() as session:
                url = f"https://2captcha.com/res.php?key={self.captcha_api_key}&action=getbalance&json=1"
                async with session.get(url) as resp:
                    result = await resp.json()
                    if result.get('status') == 1:
                        balance = result.get('request')
                        await ctx.send(f"```💰 2Captcha Balance: ${balance}```")
                    else:
                        await ctx.send(f"```❌ Failed to check balance: {result.get('request')}```")
        except Exception as e:
            await ctx.send(f"```❌ Error checking balance: {str(e)}```")

    # ===== HYPESQUAD CHANGER =====
    @commands.command(aliases=["hs", "badge"])
    async def hypesquad(self, ctx, house: str = None):
        """Change your Hypesquad house (Balance, Bravery, Brilliance) or remove badge"""
        
        hypesquad_map = {
            "balance": "HOUSE_BALANCE",
            "bravery": "HOUSE_BRAVERY",
            "brilliance": "HOUSE_BRILLIANCE",
            "none": None,
            "remove": None
        }
        
        if not house:
            await ctx.send("```Usage: .hypesquad <balance|bravery|brilliance|none>```", delete_after=5)
            return
        
        house = house.lower()
        if house not in hypesquad_map:
            await ctx.send(f"```❌ Invalid house. Use: balance, bravery, brilliance, or none```", delete_after=5)
            return
        
        house_id = hypesquad_map[house]
        
        try:
            if house_id is None:
                # Remove hypesquad badge
                route = discord.http.Route("DELETE", "/users/@me/hypesquad-online")
                await self.bot.http.request(route)
                await ctx.send("```✅ Hypesquad badge removed.```", delete_after=5)
            else:
                # Set hypesquad house
                route = discord.http.Route("POST", "/users/@me/hypesquad-online")
                await self.bot.http.request(route, json={"house_id": house_id})
                house_name = {"HOUSE_BALANCE": "Balance", "HOUSE_BRAVERY": "Bravery", "HOUSE_BRILLIANCE": "Brilliance"}[house_id]
                await ctx.send(f"```✅ Changed Hypesquad house to {house_name}.```", delete_after=5)
        except Exception as e:
            await ctx.send(f"```❌ Error: {str(e)[:60]}```", delete_after=5)

    # ===== STATUS ROTATOR =====
    @commands.command(aliases=["statuslist", "addstatus"])
    async def setstatus(self, ctx, *, status: str = None):
        """Add a status to the rotation list"""
        
        if not status:
            if not self.status_list:
                await ctx.send("```📋 Status list is empty.```", delete_after=5)
            else:
                status_text = "\n".join([f"[{i+1}] {s}" for i, s in enumerate(self.status_list)])
                await ctx.send(f"```📋 Status Rotation List:\n{status_text}```", delete_after=5)
            return
        
        # Add status
        self.status_list.append(status)
        await ctx.send(f"```✅ Added status: {status}\nTotal statuses: {len(self.status_list)}```", delete_after=5)

    @commands.command(aliases=["rmstatus", "delstatus"])
    async def removestatus(self, ctx, index: int = None):
        """Remove a status from rotation by index"""
        
        if not self.status_list:
            await ctx.send("```❌ Status list is empty.```", delete_after=5)
            return
        
        if index is None:
            await ctx.send("```Usage: .removestatus <index>\nUse .setstatus to see list```", delete_after=5)
            return
        
        try:
            index = int(index) - 1
            if 0 <= index < len(self.status_list):
                removed = self.status_list.pop(index)
                await ctx.send(f"```✅ Removed: {removed}```", delete_after=5)
            else:
                await ctx.send(f"```❌ Index out of range (1-{len(self.status_list)})```", delete_after=5)
        except ValueError:
            await ctx.send("```❌ Invalid index.```", delete_after=5)

    @commands.command(aliases=["clearstatuses"])
    async def clearstatus(self, ctx):
        """Clear all statuses from rotation"""
        self.status_list.clear()
        self.status_rotation.stop()
        await ctx.send("```✅ Cleared all statuses and stopped rotation.```", delete_after=5)

    @commands.command(aliases=["rotspeed"])
    async def statusspeed(self, ctx, seconds: int = None):
        """Change status rotation speed (default: 60 seconds)"""
        
        if seconds is None:
            await ctx.send("```Usage: .statusspeed <seconds>\nExample: .statusspeed 30```", delete_after=5)
            return
        
        if seconds < 5:
            await ctx.send("```❌ Minimum speed is 5 seconds.```", delete_after=5)
            return
        
        self.status_rotation.change_interval(seconds=seconds)
        await ctx.send(f"```✅ Status rotation speed set to {seconds} seconds.```", delete_after=5)

    @commands.command(aliases=["rotnow"])
    async def rotatestatus(self, ctx):
        """Manually rotate to next status"""
        
        if not self.status_list:
            await ctx.send("```❌ No statuses in rotation list.```", delete_after=5)
            return
        
        self.status_index = (self.status_index + 1) % len(self.status_list)
        status = self.status_list[self.status_index]
        
        try:
            payload = {
                "custom_status": {
                    "text": status
                }
            }
            route = discord.http.Route("PATCH", "/api/v9/users/@me/settings-proto/1")
            await self.bot.http.request(route, json=payload)
            await ctx.send(f"```✅ Current status: {status}```", delete_after=5)
        except Exception as e:
            await ctx.send(f"```❌ Error: {str(e)[:60]}```", delete_after=5)

    @tasks.loop(seconds=60)
    async def status_rotation(self):
        """Automatically rotate through statuses"""
        if not self.status_list:
            return
        
        self.status_index = (self.status_index + 1) % len(self.status_list)
        status = self.status_list[self.status_index]
        
        try:
            payload = {
                "custom_status": {
                    "text": status
                }
            }
            route = discord.http.Route("PATCH", "/api/v9/users/@me/settings-proto/1")
            await self.bot.http.request(route, json=payload)
        except Exception as e:
            print(f"[STATUS ROTATOR] Error changing status: {e}")

    @status_rotation.before_loop
    async def before_rotation(self):
        """Wait for bot to be ready before starting rotation"""
        await self.bot.wait_until_ready()

async def setup(bot):
    await bot.add_cog(Profile(bot))
