"""
AI Marketing Agency - Agents
============================
3-Agent Architecture:
1. ResearchNamingAgent - Research + Name Generation + Validation
2. BrandCreativeAgent - Content + Design (only for validated names)
3. AccountManagerAgent - Client-facing (after CD approval)
"""

from agents.research_naming_agent import ResearchNamingAgent
from agents.brand_creative_agent import BrandCreativeAgent
from agents.account_manager_agent import AccountManagerAgent

__all__ = [
    "ResearchNamingAgent",
    "BrandCreativeAgent",
    "AccountManagerAgent"
]
