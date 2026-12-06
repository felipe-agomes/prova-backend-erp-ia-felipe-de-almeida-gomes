from app.core.queue import get_redis_settings
from app.worker.tasks.estoque import verificar_estoque_baixo


class WorkerSettings:
    functions = [verificar_estoque_baixo]
    redis_settings = get_redis_settings()
    health_check_interval = 60
