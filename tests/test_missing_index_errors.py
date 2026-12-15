"""Unit tests for recognising a missing-index error from FT.INFO.

The server's wording has changed across releases, so each known text is pinned
here. The texts were captured from ``FT.INFO nope`` on each image:

- redis:8.2 (8.2.11) and redis:8.4 (8.4.10): ``nope: no such index``
- redis:latest (8.12.0, search 81201): ``SEARCH_INDEX_NOT_FOUND Index not found: nope``

``Unknown index name`` is the text of older search module releases.
"""

from unittest.mock import AsyncMock, MagicMock

import pytest
import redis

from sql_redis.schema import (
    AsyncSchemaRegistry,
    SchemaRegistry,
    _is_missing_index_error,
)

MISSING_INDEX_TEXTS = [
    "SEARCH_INDEX_NOT_FOUND Index not found: nope",
    "nope: no such index",
    "Unknown index name",
]

OTHER_ERROR_TEXTS = [
    "SEARCH_SYNTAX Syntax error at offset 3 near foo",
    "WRONGTYPE Operation against a key holding the wrong kind of value",
    "unknown command 'FT.INFO'",
]


@pytest.mark.parametrize("text", MISSING_INDEX_TEXTS)
def test_missing_index_text_is_recognised(text: str) -> None:
    assert _is_missing_index_error(redis.ResponseError(text))


@pytest.mark.parametrize("text", OTHER_ERROR_TEXTS)
def test_other_error_text_is_not_recognised(text: str) -> None:
    assert not _is_missing_index_error(redis.ResponseError(text))


@pytest.mark.parametrize("text", MISSING_INDEX_TEXTS)
def test_sync_registry_returns_empty_schema(text: str) -> None:
    client = MagicMock()
    client.execute_command.side_effect = redis.ResponseError(text)

    assert SchemaRegistry(client).get_schema("nope") == {}


@pytest.mark.parametrize("text", MISSING_INDEX_TEXTS)
async def test_async_registry_returns_empty_schema(text: str) -> None:
    client = MagicMock()
    client.execute_command = AsyncMock(side_effect=redis.ResponseError(text))
    registry = AsyncSchemaRegistry(client)

    await registry.ensure_schema("nope")

    assert registry.get_schema("nope") == {}


@pytest.mark.parametrize("text", OTHER_ERROR_TEXTS)
def test_sync_registry_raises_other_errors(text: str) -> None:
    client = MagicMock()
    client.execute_command.side_effect = redis.ResponseError(text)

    with pytest.raises(redis.ResponseError):
        SchemaRegistry(client).get_schema("nope")


@pytest.mark.parametrize("text", OTHER_ERROR_TEXTS)
async def test_async_registry_raises_other_errors(text: str) -> None:
    client = MagicMock()
    client.execute_command = AsyncMock(side_effect=redis.ResponseError(text))

    with pytest.raises(redis.ResponseError):
        await AsyncSchemaRegistry(client).ensure_schema("nope")
