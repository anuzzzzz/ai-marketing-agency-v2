"""
AI Marketing Agency - Base Agent
================================
Base class for all agents with common functionality
"""

from abc import ABC, abstractmethod
from typing import Any, Dict
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import SystemMessage, HumanMessage

import config


class BaseAgent(ABC):
    """Base class for all marketing agency agents."""
    
    def __init__(self, name: str, temperature: float = None):
        self.name = name
        self.temperature = temperature or config.LLM_TEMPERATURE
        self.llm = ChatAnthropic(
            model=config.LLM_MODEL,
            temperature=self.temperature,
            max_tokens=config.LLM_MAX_TOKENS,
            api_key=config.ANTHROPIC_API_KEY
        )
    
    @property
    @abstractmethod
    def system_prompt(self) -> str:
        """Return the system prompt for this agent."""
        pass
    
    @abstractmethod
    async def run(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the agent's main logic and return updated state."""
        pass
    
    async def invoke_llm(self, user_message: str) -> str:
        """Invoke the LLM with system prompt and user message."""
        messages = [
            SystemMessage(content=self.system_prompt),
            HumanMessage(content=user_message)
        ]
        response = await self.llm.ainvoke(messages)
        return response.content
    
    def log(self, message: str):
        """Log a message with agent name prefix."""
        print(f"[{self.name}] {message}")
