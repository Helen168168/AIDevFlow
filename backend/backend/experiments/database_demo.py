import asyncio

from sqlalchemy import text

from backend.database.db import async_engine, dispose_database


async def main() -> None:

    try:
        print("Engine:", type(async_engine))
        print("连接池:", async_engine.pool.status())

        async with async_engine.connect() as conn:

            print("Connection:", type(conn))
            print("连接池:", async_engine.pool.status())

            result = await conn.scalar(text("SELECT 1"))

            print("SQL 执行结果:", result)

        print("退出后的连接池:", async_engine.pool.status())

    finally:
        await dispose_database()


asyncio.run(main())
