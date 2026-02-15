"""
AI Marketing Agency - Research Agent
=====================================
Competitive intelligence and reference extraction using Search APIs
"""

import json
from typing import Any, Dict, List, Optional
from pathlib import Path

from tavily import TavilyClient

from agents.base_agent import BaseAgent
import config


class ResearchAgent(BaseAgent):
    """
    Research Agent - Gathers competitive intelligence and extracts references.
    
    Uses Search APIs (Tavily) - NOT DOM scraping.
    Outputs structured research brief for downstream agents.
    """
    
    def __init__(self):
        super().__init__(name="ResearchAgent", temperature=0.3)  # Lower temp for analysis
        self.tavily = TavilyClient(api_key=config.TAVILY_API_KEY)
        self.anti_patterns = self._load_anti_patterns()
    
    def _load_anti_patterns(self) -> dict:
        """Load the anti-patterns seed data."""
        anti_patterns_path = config.DATA_DIR / "anti_patterns.json"
        if anti_patterns_path.exists():
            with open(anti_patterns_path, "r") as f:
                return json.load(f)
        return {}
    
    @property
    def system_prompt(self) -> str:
        return """You are a senior brand strategist and competitive intelligence analyst.

Your role is to analyze search results and extract actionable insights for brand development.

IMPORTANT GUIDELINES:
1. Be SPECIFIC - avoid generic advice. Name actual brands, cite specific patterns.
2. Identify CLICHÉS ruthlessly - what is overdone in this category?
3. Find WHITE SPACE - what is no one doing that could work?
4. Extract REFERENCE insights - if a film/brand is mentioned, decode its visual and tonal language.

OUTPUT FORMAT:
Always respond with valid JSON matching the research brief schema.
Never include markdown formatting or code blocks - just raw JSON.

When analyzing competitors, consider:
- Visual identity patterns (colors, typography, imagery)
- Verbal patterns (taglines, tone, vocabulary)
- Positioning patterns (claims, differentiators)
- Pricing and channel patterns

When identifying clichés, be specific about:
- Which brands use them
- How frequently they appear
- Why they're overused

When finding white space, assess:
- Why it's untapped
- Risk level (low/medium/high)
- Potential for the client"""

    async def run(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Execute research workflow and return updated state."""
        self.log("Starting research...")
        
        brief = state["client_brief"]
        
        # 1. Run competitive intelligence searches
        self.log("Gathering competitive intelligence...")
        competitive_results = await self._search_competitors(brief)
        
        # 2. Extract film/brand references if provided
        self.log("Extracting reference insights...")
        reference_results = await self._extract_references(brief)
        
        # 3. Analyze admired brands
        self.log("Analyzing admired brands...")
        brand_references = await self._analyze_admired_brands(brief)
        
        # 4. Synthesize all research into structured brief
        self.log("Synthesizing research brief...")
        research_brief = await self._synthesize_research(
            brief=brief,
            competitive=competitive_results,
            references=reference_results,
            admired_brands=brand_references
        )
        
        # Cache any new references
        if reference_results:
            self._cache_reference(reference_results)
        
        self.log("Research complete!")
        
        return {
            **state,
            "research_brief": research_brief,
            "current_step": "content",
            "updated_at": self._get_timestamp()
        }
    
    async def _search_competitors(self, brief: dict) -> List[dict]:
        """Search for competitive intelligence."""
        category = brief.get("product_description", "")
        competitors = brief.get("competitors", [])
        market = brief.get("market", "India")  # Default to India
        
        queries = [
            f"top {category} brands {market} positioning taglines brand identity",
            f"{category} brand design packaging visual identity {market}",
            f"best {category} companies {market} marketing strategy",
        ]
        
        # Add competitor-specific searches
        for competitor in competitors[:3]:  # Limit to top 3
            queries.append(f"{competitor} brand positioning tagline visual identity {market}")
        
        results = []
        for query in queries:
            try:
                response = self.tavily.search(
                    query=query,
                    search_depth="advanced",
                    max_results=config.MAX_SEARCH_RESULTS
                )
                results.append({
                    "query": query,
                    "results": response.get("results", [])
                })
            except Exception as e:
                self.log(f"Search error for '{query}': {e}")
        
        return results
    
    async def _extract_references(self, brief: dict) -> Optional[dict]:
        """Extract visual and tonal language from film/brand reference."""
        brand_film = brief.get("brand_film", {})
        film_name = brand_film.get("film", "")
        
        if not film_name:
            return None
        
        # Check cache first
        cached = self._get_cached_reference(film_name, "film")
        if cached:
            self.log(f"Using cached reference for '{film_name}'")
            return cached
        
        # Search for film visual analysis
        try:
            response = self.tavily.search(
                query=f"{film_name} film cinematography color palette visual style aesthetic analysis",
                search_depth="advanced",
                max_results=5
            )
            
            # Use LLM to extract structured reference
            search_content = json.dumps(response.get("results", []))
            
            extraction_prompt = f"""Analyze this search data about the film "{film_name}" and extract its visual and tonal language.

Search results:
{search_content}

Client's reason for choosing this film:
{brand_film.get("why", "Not specified")}

Respond with JSON in this exact format:
{{
    "source": "{film_name}",
    "source_type": "film",
    "visual_language": {{
        "colors": [
            {{"hex": "#XXXXXX", "role": "primary|secondary|accent", "mood": "description"}}
        ],
        "typography": {{"style": "name", "weight": "description", "feeling": "description"}},
        "composition": "description of framing and composition style",
        "texture": "description of texture and finish"
    }},
    "tonal_language": {{
        "voice": "description of voice style",
        "pacing": "description of pacing",
        "vocabulary_level": "description"
    }},
    "best_for": ["type of brand 1", "type of brand 2"]
}}"""
            
            extraction = await self.invoke_llm(extraction_prompt)
            return json.loads(extraction)
            
        except Exception as e:
            self.log(f"Reference extraction error: {e}")
            return None
    
    async def _analyze_admired_brands(self, brief: dict) -> List[dict]:
        """Analyze brands the client admires."""
        admired_brands = brief.get("admired_brands", [])
        
        results = []
        for brand_info in admired_brands[:3]:  # Limit to 3
            brand_name = brand_info.get("brand", "")
            why_admired = brand_info.get("why", "")
            
            if not brand_name:
                continue
            
            try:
                response = self.tavily.search(
                    query=f"{brand_name} brand identity design positioning strategy",
                    search_depth="basic",
                    max_results=3
                )
                
                analysis_prompt = f"""Analyze this brand for what could be borrowed vs avoided.

Brand: {brand_name}
Why client admires it: {why_admired}

Search results:
{json.dumps(response.get("results", []))}

Respond with JSON:
{{
    "brand": "{brand_name}",
    "what_to_steal": "specific elements worth borrowing",
    "what_to_avoid": "potential pitfalls or elements that won't translate"
}}"""
                
                analysis = await self.invoke_llm(analysis_prompt)
                results.append(json.loads(analysis))
                
            except Exception as e:
                self.log(f"Brand analysis error for '{brand_name}': {e}")
        
        return results
    
    async def _synthesize_research(
        self,
        brief: dict,
        competitive: List[dict],
        references: Optional[dict],
        admired_brands: List[dict]
    ) -> dict:
        """Synthesize all research into structured brief."""
        
        synthesis_prompt = f"""Synthesize this research into a comprehensive research brief.

CLIENT BRIEF SUMMARY:
- Product: {brief.get("product_description")}
- Market: {brief.get("market", "India")}
- Price point: {brief.get("price_point")}
- Differentiator: {brief.get("differentiator")}
- Anti-feel: {brief.get("brand_anti_feel")}
- Unexpected element: {brief.get("unexpected_element")}

COMPETITIVE SEARCH RESULTS:
{json.dumps(competitive, indent=2)}

KNOWN ANTI-PATTERNS (from our library):
{json.dumps(self.anti_patterns, indent=2)}

ADMIRED BRAND ANALYSIS:
{json.dumps(admired_brands, indent=2)}

REFERENCE EXTRACTION:
{json.dumps(references, indent=2) if references else "No film reference provided"}

Create a research brief in this exact JSON format:
{{
    "category_analysis": {{
        "total_competitors_found": <number>,
        "market_saturation": "low|medium|high",
        "dominant_positioning": "description"
    }},
    "success_patterns": {{
        "what_works": [
            {{"pattern": "description", "example_brands": ["brand1", "brand2"], "why_effective": "explanation"}}
        ]
    }},
    "cliches_to_avoid": {{
        "visual": [
            {{"pattern": "description", "frequency": "seen in X of 10 brands", "example_brands": ["brand1"]}}
        ],
        "verbal": [
            {{"pattern": "description", "frequency": "description", "example_usage": "quote"}}
        ],
        "naming": [
            {{"pattern": "description", "examples": ["name1", "name2"]}}
        ]
    }},
    "white_space": [
        {{"opportunity": "description", "why_untapped": "explanation", "risk_level": "low|medium|high"}}
    ],
    "reference_extraction": {json.dumps(references) if references else "null"},
    "brand_references": {json.dumps(admired_brands)},
    "tension_suggestion": {{
        "paradox": "the tension to hold",
        "example_execution": "how it could manifest"
    }}
}}

Be specific and actionable. Reference actual brands and patterns from the search results.
Include at least 3 items in each array where applicable."""

        response = await self.invoke_llm(synthesis_prompt)
        
        try:
            return json.loads(response)
        except json.JSONDecodeError as e:
            self.log(f"JSON parse error in synthesis: {e}")
            # Return a minimal valid structure
            return {
                "category_analysis": {"total_competitors_found": 0, "market_saturation": "unknown", "dominant_positioning": "unknown"},
                "success_patterns": {"what_works": []},
                "cliches_to_avoid": {"visual": [], "verbal": [], "naming": []},
                "white_space": [],
                "reference_extraction": references,
                "brand_references": admired_brands,
                "tension_suggestion": {"paradox": "", "example_execution": ""},
                "raw_response": response  # Include raw for debugging
            }
    
    def _get_cached_reference(self, name: str, ref_type: str) -> Optional[dict]:
        """Check if a reference is already cached."""
        folder = "films" if ref_type == "film" else "brands"
        filename = name.lower().replace(" ", "-") + ".json"
        cache_path = config.REFERENCE_LIBRARY_DIR / folder / filename
        
        if cache_path.exists():
            with open(cache_path, "r") as f:
                return json.load(f)
        return None
    
    def _cache_reference(self, reference: dict):
        """Cache a reference for future use."""
        if not reference:
            return
        
        name = reference.get("source", "")
        ref_type = reference.get("source_type", "brand")
        
        if not name:
            return
        
        folder = "films" if ref_type == "film" else "brands"
        filename = name.lower().replace(" ", "-") + ".json"
        cache_path = config.REFERENCE_LIBRARY_DIR / folder / filename
        
        reference["times_referenced"] = reference.get("times_referenced", 0) + 1
        
        with open(cache_path, "w") as f:
            json.dump(reference, f, indent=2)
        
        self.log(f"Cached reference: {cache_path}")
    
    def _get_timestamp(self) -> str:
        """Get current timestamp in ISO format."""
        from datetime import datetime
        return datetime.now().isoformat()
