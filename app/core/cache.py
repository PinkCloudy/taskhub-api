import logging
from typing import cast

from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.core.config import get_settings
from app.models.task import TaskPriority, TaskStatus

logger = logging.getLogger(__name__)


class TaskCache:
    def __init__(self) -> None:
        settings = get_settings()
        self.redis_url = settings.redis_url
        self.ttl_seconds = settings.task_cache_ttl_seconds
        self.enabled = settings.redis_cache_enabled

    def build_list_key(
        self,
        *,
        project_id: int,
        status: TaskStatus | None,
        priority: TaskPriority | None,
        assignee_id: int | None,
        page: int,
        limit: int,
    ) -> str:
        return ":".join(
            (
                "taskhub",
                "tasks",
                str(project_id),
                status.value if status is not None else "all-statuses",
                priority.value if priority is not None else "all-priorities",
                str(assignee_id) if assignee_id is not None else "all-assignees",
                str(page),
                str(limit),
            )
        )

    async def get(self, key: str) -> str | None:
        if not self.enabled:
            return None
        client = self._client()
        try:
            value = await client.get(key)
            return str(value) if value is not None else None
        except RedisError:
            logger.warning("Redis unavailable; reading task list from database")
            return None
        finally:
            await client.aclose()

    async def set(self, key: str, value: str) -> None:
        if not self.enabled:
            return
        client = self._client()
        try:
            await client.set(key, value, ex=self.ttl_seconds)
        except RedisError:
            logger.warning("Redis unavailable; task response was not cached")
        finally:
            await client.aclose()

    async def invalidate_project(self, project_id: int) -> None:
        if not self.enabled:
            return
        client = self._client()
        try:
            keys = [
                key
                async for key in client.scan_iter(match=f"taskhub:tasks:{project_id}:*")
            ]
            if keys:
                await client.delete(*keys)
        except RedisError:
            logger.warning("Redis unavailable; task cache could not be invalidated")
        finally:
            await client.aclose()

    def _client(self) -> Redis:
        return cast(
            Redis,
            Redis.from_url(
                self.redis_url,
                encoding="utf-8",
                decode_responses=True,
            ),
        )
