"""Standalone minimal Level-1 socket protocol & math helpers for MycoNet."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Optional, Protocol, runtime_checkable


def _clamp(val: float, lo: float, hi: float) -> float:
    return lo if val < lo else (hi if val > hi else val)


@dataclass(frozen=True)
class ModelCapability:
    model_id: str
    tier: str = "lightweight"
    metabolic_cost: float = 0.06
    max_context: int = 8192


@dataclass(frozen=True)
class ModelOutput:
    payload: str
    confidence: float
    latency_ms: float
    metadata: Dict[str, Any] = field(default_factory=dict)


@runtime_checkable
class Order1ModelProtocol(Protocol):
    @property
    def capability(self) -> ModelCapability: ...
    def infer(self, prompt: str, context: Optional[Dict[str, Any]] = None) -> ModelOutput: ...
