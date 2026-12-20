"""MCP stdio server for local Brain Memory records."""

from mcp.server.fastmcp import FastMCP

from config import settings
from service.memory_store import MemoryStore

mcp = FastMCP('Brain Memory')
store = MemoryStore(settings.memory_db_path)


@mcp.tool()
def search_memories(query: str = '', tag: str = '', limit: int = 5) -> dict:
    """Search saved knowledge by words in title/body and optional exact tag."""
    return store.search(query, tag or None, max(1, min(limit, 20)))


@mcp.tool()
def get_memory(memory_id: str) -> dict:
    """Read a saved memory by its ID."""
    return store.get(memory_id) or {'error': 'Memory not found'}


@mcp.tool()
def save_memory(title: str, content: str, tags: list[str] | None = None) -> dict:
    """Save a knowledge record when explicitly requested by the user."""
    title, content = title.strip(), content.strip()
    tags = tags or []
    if not title or not content or len(title) > 200 or len(content) > 100000:
        raise ValueError('A non-empty title and content within size limits are required')
    if len(tags) > 30 or any(len(tag.strip()) > 50 for tag in tags):
        raise ValueError('At most 30 tags of up to 50 characters are allowed')
    return store.create(title, content, tags)


if __name__ == '__main__':
    mcp.run(transport='stdio')
