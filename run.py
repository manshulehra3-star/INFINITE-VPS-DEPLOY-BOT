import asyncio, os
from dotenv import load_dotenv
from db import init_db
from bot import bot

load_dotenv()

async def main():
    await init_db()
    async with bot:
        await bot.start(os.environ["DISCORD_TOKEN"])

if __name__ == "__main__":
    asyncio.run(main())
