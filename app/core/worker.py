from app.core.queue import get_redis_settings


class WorkerSettings:
    functions = []
    redis_settings = get_redis_settings()
