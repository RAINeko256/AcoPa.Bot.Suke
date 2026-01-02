import os
import asyncio
import discord
from discord.ext import commands
from dotenv import load_dotenv
from models.database import init_db, close_db

# Load environment variables
load_dotenv()

# Configuration
TOKEN = os.getenv('DISCORD_BOT_TOKEN')
GUILD_ID = os.getenv('GUILD_ID')

# Intents
intents = discord.Intents.default()
intents.message_content = True

class MusicBot(commands.Bot):
    def __init__(self):
        super().__init__(
            command_prefix='!',
            intents=intents,
            help_command=None
        )

    async def setup_hook(self):
        # Initialize Database
        print("Initializing Database...")
        await init_db()
        print("Database Initialized.")

        # Load Extensions
        initial_extensions = [
            'listeners.monitor',
            'commands.gacha_song',
            'commands.dev.sync_db'
        ]

        for extension in initial_extensions:
            try:
                await self.load_extension(extension)
                print(f"Loaded extension: {extension}")
            except Exception as e:
                print(f"Failed to load extension {extension}: {e}")

        # Sync commands (optional, usually better to do manually or global sync)
        # if GUILD_ID:
        #     guild = discord.Object(id=GUILD_ID)
        #     self.tree.copy_global_to(guild=guild)
        #     await self.tree.sync(guild=guild)
        
    async def close(self):
        await close_db()
        await super().close()

    async def on_ready(self):
        # await self.tree.sync(guild=GUILD_ID)
        await self.tree.sync()
        print(f'Logged in as {self.user} (ID: {self.user.id})')
        print('------')

def main():
    if not TOKEN:
        print("Error: DISCORD_BOT_TOKEN not found in .env")
        return

    bot = MusicBot()
    bot.run(TOKEN)

if __name__ == '__main__':
    main()
