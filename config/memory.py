# config/memory.py
# LangGraph state checkpointer and memory manager.

from __future__ import annotations

from langgraph.checkpoint.memory import MemorySaver

_memory_saver: MemorySaver | None = None

def get_short_term_memory() -> MemorySaver:
    """Returns a singleton in-memory checkpointer for LangGraph execution state."""
    global _memory_saver
    if _memory_saver is None:
        _memory_saver = MemorySaver()
    return _memory_saver
