import asyncio

from app.db.migrate import main

if __name__ == "__main__":
    asyncio.run(main())
