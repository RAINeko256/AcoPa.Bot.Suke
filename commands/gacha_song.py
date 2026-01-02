import discord
from discord.ext import commands
from discord import app_commands
from models.schema import Songs

class GachaSong(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="gacha-song", description="Get a random song recommendation")
    async def gacha_song(self, interaction: discord.Interaction):
        # Count songs
        count = await Songs.all().count()
        if count == 0:
            await interaction.response.send_message("まだ曲が登録されていません！", ephemeral=True)
            return

        # Get random song
        # SQLite supports RANDOM(). Tortoise via Count/Random?
        # Tortoise logic:
        # song = await Songs.annotate(order=Random()).order_by('order').first()  <-- This might be DB specific
        # Simple alternative if not huge DB: Fetch all IDs, pick one? No, inefficient.
        # SQLite: .annotate(uuid=Random()).order_by('uuid')?
        
        # Let's try native SQL or the annotate approach if Random is available.
        # Tortoise doesn't have a built-in Random function wrapper in all versions nicely.
        # However, `from tortoise.contrib.sqlite.functions import Random` might work?
        # Or generic function.
        
        # Safe fallback: Get random offset.
        import random
        offset = random.randint(0, count - 1)
        song = await Songs.all().offset(offset).first()
        
        if song:
            await interaction.response.send_message(
                f"🎵 おすすめの一曲: {song.url}\nコメント: {song.comment}",
                ephemeral=True
            )
        else:
            await interaction.response.send_message("エラーが発生しました。", ephemeral=True)

async def setup(bot):
    await bot.add_cog(GachaSong(bot))
