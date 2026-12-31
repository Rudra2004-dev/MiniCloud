"""Run the deployment worker: uv run python worker.py"""

import logging
import os

from rq import SimpleWorker, Worker

from app.core.queue import deployment_queue, redis_connection


def main() -> None:
    logging.basicConfig(level=logging.INFO)

    # Windows cannot fork, so jobs run inside the worker process there.
    worker_class = SimpleWorker if os.name == "nt" else Worker
    worker = worker_class([deployment_queue], connection=redis_connection)

    # The scheduler is what re-queues delayed retries.
    worker.work(with_scheduler=True)


if __name__ == "__main__":
    main()
