from tortoise import Tortoise, run_async
import os

async def init_db():
    # Helper to initialize the database
    await Tortoise.init(
        db_url='sqlite://data/db.sqlite3',
        modules={'models': ['models.schema']}
    )
    # Generate the schema
    await Tortoise.generate_schemas()

async def close_db():
    await Tortoise.close_connections()
