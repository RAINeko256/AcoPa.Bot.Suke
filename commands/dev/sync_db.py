import discord
from discord.ext import commands, tasks
from discord import app_commands
import os
import re
from models.schema import Users, Songs
from tortoise.exceptions import DoesNotExist

# Re-using constants (Should strictly be in a config/util)
ALLOWED_DOMAINS = [
    'youtube.com', 'youtu.be',
    'spotify.com',
    'music.apple.com',
    'music.youtube.com',
    'nicovideo.jp', 'nico.ms'
]
URL_PATTERN = re.compile(r'https?://(?:[-\w./?%&=+!#;:@()*$,])+')


class SyncDB(commands.Cog):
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

    @app_commands.command(name="sync-db", description="過去のメッセージをデータベースに同期します (管理者のみ実行可能)")
    @app_commands.checks.has_permissions(administrator=True)
    async def sync_db(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)

        thread = self.bot.get_channel(self.target_thread_id)
        if not thread:
            # Try fetching if not in cache
            try:
                thread = await self.bot.fetch_channel(self.target_thread_id)
            except discord.NotFound:
                await interaction.followup.send(f"Target thread (ID: {self.target_thread_id}) not found.")
                return

        added_count = 0
        skipped_count = 0

        async for message in thread.history(limit=None, oldest_first=True):
            if message.author.bot:
                continue

            urls = self.extract_urls(message.content)
            if len(urls) != 1:
                continue
            url = urls[0]
            if not self.is_allowed_domain(url):
                continue

            exists = await Songs.filter(url=url, message_id=message.id).exists()
            if not exists:
                comment = message.content.replace(url, "").strip()
                await Songs.create(
                    url=url,
                    user_id=message.author.id,
                    comment=comment,
                    created_at=message.created_at,
                    message_id=message.id
                )
                user, _ = await Users.get_or_create(user_id=message.author.id)
                if not user.last_post_at or user.last_post_at < message.created_at:
                    user.last_post_at = message.created_at
                    await user.save()
                added_count += 1
            else:
                skipped_count += 1

            # ✅ リアクションがなければ付ける
            has_reaction = any(str(r.emoji) == "✅" and r.me for r in message.reactions)
            if not has_reaction:
                try:
                    await message.add_reaction("✅")
                except Exception:
                    pass

        await interaction.followup.send(f"Sync complete. Added: {added_count}, Skipped: {skipped_count}")


async def setup(bot):
    await bot.add_cog(SyncDB(bot))
