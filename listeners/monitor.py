import discord
from discord.ext import commands
import re
import os
from datetime import datetime, timedelta, time
from models.schema import Users, Songs
from tortoise.exceptions import DoesNotExist

# Allowed domains
ALLOWED_DOMAINS = [
    'youtube.com', 'youtu.be',
    'spotify.com',
    'music.apple.com',
    'music.youtube.com',
    'nicovideo.jp', 'nico.ms'
]
pattern = "https?://[A-Za-z0-9_/:%#$&?()~.=+-]+?(?=https?:|[^A-Za-z0-9_/:%#$&?()~.=+-]|$)"
# URL Regex (Simple one, can be improved)
URL_PATTERN = re.compile(pattern)

class DuplicatePostersView(discord.ui.View):
    def __init__(self, posters_info):
        super().__init__(timeout=60)
        self.posters_info = posters_info # List of strings "Name (ID)"

    @discord.ui.button(label="全員見る", style=discord.ButtonStyle.secondary)
    async def show_all(self, interaction: discord.Interaction, button: discord.ui.Button):
        content = "投稿した人たち:\n" + "\n".join(self.posters_info)
        await interaction.response.send_message(content, ephemeral=True)

class Monitor(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.target_thread_id = int(os.getenv('TARGET_THREAD_ID') or 0)

    def extract_urls(self, text):
        return URL_PATTERN.findall(text)

    def is_allowed_domain(self, url):
        for domain in ALLOWED_DOMAINS:
            if domain in url:
                return True
        return False

    async def get_or_create_user(self, user_id):
        user, _ = await Users.get_or_create(user_id=user_id)
        return user

    @commands.Cog.listener()
    async def on_message(self, message):
        # Ignore bot messages
        if message.author.bot:
            return
        
        # Check if it's the target thread
        if message.channel.id != self.target_thread_id:
            return

        urls = self.extract_urls(message.content)
        
        # 1. Check URL count
        if len(urls) != 1:
            await self.handle_violation(message, "投稿にはURLを1つだけ含めてください。")
            return

        url = urls[0]

        # 2. Check Domain
        if not self.is_allowed_domain(url):
            await self.handle_violation(message, f"許可されていないドメインです。\n対象URL: {url}")
            return

        # 3. Check 1 post per day
        user = await self.get_or_create_user(message.author.id)
        now = datetime.now() # JST handling might be needed depending on system time, but user said "Server local JST"
        # Since I cannot control server time easily, I'll assume system time is JST or convert if needed.
        # The prompt says "Timezone: JST (Asia/Tokyo) unified".
        # Python's datetime.now() returns local time. If the server is not JST, this logic might be wrong.
        # Ideally we use timezone aware objects.
        
        # Let's use simple logic: Reset at 0:00.
        # If last_post_at is today, violation.
        
        if user.last_post_at:
            # Check if last_post_at is 'today'
            last_date = user.last_post_at.date()
            current_date = now.date()
            
            if last_date == current_date:
                # New Logic: Check if the previous post still exists
                # Find the song posted by this user today
                # We need to filter by user and created_at range (today)
                start_of_day = datetime.combine(current_date, time.min)
                end_of_day = datetime.combine(current_date, time.max)
                
                todays_song = await Songs.filter(
                    user_id=message.author.id, 
                    created_at__gte=start_of_day, 
                    created_at__lte=end_of_day
                ).first()
                
                if todays_song:
                    if todays_song.message_id:
                        try:
                            # Try to fetch the message
                            target_channel = message.channel
                            # If target_channel is not where the message was (unlikely for thread), 
                            # we might need self.bot.get_channel, but usually it's the same channel.
                            # Since we monitor only one channel, message.channel is correct.
                            if message.channel.id == self.target_thread_id:
                                await message.channel.fetch_message(todays_song.message_id)
                                # If successful (no raise), it exists.
                                await self.handle_violation(message, "1日1回までしか投稿できません。")
                                return
                        except discord.NotFound:
                            # Message deleted. Remove from DB and allow new post.
                            await todays_song.delete()
                            pass # Proceed to save new song
                        except discord.Forbidden:
                            # Cannot verify, assume exists? Or assume deleted? 
                            # Safer to assume exists to prevent spam if bot lacks perm.
                            await self.handle_violation(message, "1日1回までしか投稿できません。(過去の投稿の確認に失敗しました)")
                            return
                        except Exception as e:
                            print(f"Error checking message: {e}")
                            pass
                    else:
                        # Legacy record without message_id. 
                        # Fallback: Assume strict limit OR check history?
                        # Strict for now as fallback.
                         await self.handle_violation(message, "1日1回までしか投稿できません。")
                         return

        # 4. Check Duplicate
        existing_songs = await Songs.filter(url=url).all()
        if existing_songs:
            posters_names = []
            posters_info = [] # For the button
            
            for s in existing_songs:
                u = self.bot.get_user(s.user_id)
                if not u:
                    try:
                        u = await self.bot.fetch_user(s.user_id)
                    except:
                        u = None
                
                name = u.display_name if u else f"Unknown({s.user_id})"
                posters_names.append(name)
                posters_info.append(f"{name} ({s.user_id})")

            # Remove duplicates names if multiple posts by same user (though unlikely given 1/day limit)
            unique_posters = []
            seen = set()
            for name in posters_names:
                if name not in seen:
                    unique_posters.append(name)
                    seen.add(name)

            if len(unique_posters) >= 4:
                display_names = ", ".join(unique_posters[:3])
                view = DuplicatePostersView(posters_info)
                await message.reply(f"{display_names}さん、ほか{len(unique_posters)-3}名も知っているようです！", view=view)
            else:
                display_names = ", ".join(unique_posters)
                await message.reply(f"{display_names}さんも知っているようです！")
            
            # Note: No return here, proceed to save the new post as well.


        # 5. Save Data
        try:
            # Comment is the text without the URL
            comment = message.content.replace(url, "").strip()
            
            await Songs.create(
                url=url,
                user_id=message.author.id,
                comment=comment,
                created_at=now,
                message_id=message.id
            )
            
            # Update User last_post_at
            user.last_post_at = now
            await user.save()
            
            await message.add_reaction("✅") # Optional feedback

        except Exception as e:
            print(f"Error saving song: {e}")
            # Potentially handle unique constraint violation race condition here too

    async def handle_violation(self, message, reason):
        try:
            # await message.delete()
            dm_channel = await message.author.create_dm()
            await dm_channel.send(f"投稿を編集してください。\n理由: {reason}\n内容: {message.content}\nメッセージリンク: {message.jump_url}")
        except Exception as e:
            print(f"Failed to handle violation: {e}")

async def setup(bot):
    await bot.add_cog(Monitor(bot))
