"""Compatibility exports for the web layer.

The Agent job implementation now lives in src.agent.session. Keep these names
so older imports and tests can move gradually.
"""

from src.agent.session import AgentSession as AgentJob
from src.agent.session import AgentSessionRegistry as JobRegistry

__all__ = ["AgentJob", "JobRegistry"]
