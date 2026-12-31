from redis import Redis
from rq import Queue

from app.core.config import settings

# Establish Redis connection.
redis_connection = Redis.from_url(
    settings.REDIS_URL,
)


# Create the deployment queue.
deployment_queue = Queue(
    name=settings.REDIS_QUEUE_NAME,
    connection=redis_connection,
    default_timeout=settings.DEPLOYMENT_JOB_TIMEOUT_SECONDS,
)
