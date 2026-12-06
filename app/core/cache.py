import redis.asyncio as redis


async def get_json(client: redis.Redis, chave: str) -> str | None:
    try:
        return await client.get(chave)
    except redis.RedisError:
        return None


async def set_json(client: redis.Redis, chave: str, valor: str, ttl: int) -> None:
    try:
        await client.set(chave, valor, ex=ttl)
    except redis.RedisError:
        return None


async def delete_json(client: redis.Redis, chave: str) -> None:
    try:
        await client.delete(chave)
    except redis.RedisError:
        return None
