"""Lightweight in-process event bus.

Modules publish domain events (document.processed, entity.extracted,
search.executed, ...) and any number of subscribed handlers react. This
keeps the module registry and services decoupled; handlers run in the
publishing thread unless `sync=False` is set.
"""

import inspect
import logging
import threading
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List

logger = logging.getLogger(__name__)

Handler = Callable[["DomainEvent"], Any]


@dataclass
class DomainEvent:
    name: str
    payload: Dict[str, Any] = field(default_factory=dict)
    source: str = ""


class EventBus:
    def __init__(self) -> None:
        self._handlers: Dict[str, List[Handler]] = defaultdict(list)
        self._lock = threading.RLock()

    def register(self, event_name: str, handler: Handler) -> None:
        with self._lock:
            self._handlers[event_name].append(handler)
        logger.debug("Registered handler %s for event %s", getattr(handler, "__name__", handler), event_name)

    def publish(self, event_name: str, payload: Dict[str, Any] | None = None, source: str = "", sync: bool = False) -> None:
        event = DomainEvent(name=event_name, payload=payload or {}, source=source)
        with self._lock:
            handlers = list(self._handlers.get(event_name, []))
        for handler in handlers:
            try:
                if sync:
                    handler(event)
                else:
                    # Fire-and-forget background thread so slow reactions
                    # (indexing, notifications) never block the request.
                    t = threading.Thread(target=self._safe_call, args=(handler, event), daemon=True)
                    t.start()
            except Exception:  # pragma: no cover - defensive
                logger.exception("Event handler %s failed for %s", getattr(handler, "__name__", handler), event_name)

    def _safe_call(self, handler: Handler, event: DomainEvent) -> None:
        try:
            handler(event)
        except Exception:
            logger.exception("Event handler %s failed for %s", getattr(handler, "__name__", handler), event.name)

    def clear(self) -> None:
        with self._lock:
            self._handlers.clear()


event_bus = EventBus()
