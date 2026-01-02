import discord
from discord.ext import commands
from discord import app_commands
from models.schema import Songs
import os

class GachaSong(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.target_thread_id = int(os.getenv('TARGET_THREAD_ID') or 0)

    @app_commands.command(name="gacha-song", description="おすすめの曲をランダムに取得します")
    async def gacha_song(self, interaction: discord.Interaction):
        # Count songs
        count = await Songs.all().count()
        if count == 0:
            await interaction.response.send_message("まだ曲が登録されていません！", ephemeral=True)
            return

        # Get random song
        import random
        offset = random.randint(0, count - 1)
        song = await Songs.all().offset(offset).first()
        
        if song:
            # Construct message link
            # Format: https://discord.com/channels/{guild_id}/{channel_id}/{message_id}
            guild_id = interaction.guild_id or "@me"
            channel_id = self.target_thread_id
            
            message_link = f"https://discord.com/channels/{guild_id}/{channel_id}/{song.message_id}" if song.message_id else "不明"
            
            await interaction.response.send_message(
                f"🎵 おすすめの一曲: {song.url}\nコメント: {song.comment}\n最初に紹介された投稿へのリンク：{message_link}",
                ephemeral=True
            )
        else:
            await interaction.response.send_message("エラーが発生しました。", ephemeral=True)

async def setup(bot):
    await bot.add_cog(GachaSong(bot))
