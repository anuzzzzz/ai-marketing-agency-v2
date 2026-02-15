"""
AI Marketing Agency - Research & Naming Agent
==============================================
Combined agent: Research → Generate Names → Validate
Most efficient: research context stays hot, zero wasted work on killed names
"""

import json
from typing import Any, Dict, List, Optional
from pathlib import Path

from tavily import TavilyClient

from agents.base_agent import BaseAgent
import config


# Category families for trademark-safe name checking
CATEGORY_FAMILIES = {
    "chai": ["chai", "tea", "beverage", "drinks", "coffee", "food", "fmcg"],
    "tea": ["chai", "tea", "beverage", "drinks", "coffee", "food", "fmcg"],
    "coffee": ["coffee", "tea", "chai", "beverage", "drinks", "cafe", "food", "fmcg"],
    "beverage": ["beverage", "drinks", "tea", "coffee", "chai", "food", "fmcg"],
    "skincare": ["skincare", "beauty", "cosmetics", "personal care", "wellness", "health"],
    "beauty": ["beauty", "skincare", "cosmetics", "personal care", "makeup", "wellness"],
    "cosmetics": ["cosmetics", "beauty", "skincare", "makeup", "personal care"],
    "furniture": ["furniture", "home decor", "interiors", "homewares", "lifestyle", "home furnishing"],
    "home decor": ["home decor", "furniture", "interiors", "homewares", "lifestyle"],
    "fashion": ["fashion", "clothing", "apparel", "accessories", "lifestyle", "retail"],
    "clothing": ["clothing", "fashion", "apparel", "accessories", "lifestyle"],
    "food": ["food", "fmcg", "beverage", "snacks", "grocery", "gourmet"],
    "restaurant": ["restaurant", "cafe", "food", "hospitality", "dining"],
    "tech": ["tech", "technology", "software", "saas", "app", "digital"],
    "software": ["software", "tech", "technology", "saas", "app", "digital"],
    "fitness": ["fitness", "health", "wellness", "gym", "sports", "athleisure"],
    "wellness": ["wellness", "health", "fitness", "skincare", "lifestyle"],
    "jewelry": ["jewelry", "accessories", "fashion", "luxury", "lifestyle"],
    "watches": ["watches", "accessories", "fashion", "luxury", "lifestyle"],
}


def get_related_categories(product_description: str) -> List[str]:
    """Extract related categories from product description."""
    product_lower = product_description.lower()
    
    related = set()
    for keyword, family in CATEGORY_FAMILIES.items():
        if keyword in product_lower:
            related.update(family)
    
    if not related:
        words = product_lower.replace("premium", "").replace("brand", "").strip().split()
        if words:
            related.add(words[-1])
    
    return list(related)


class ResearchNamingAgent(BaseAgent):
    """
    Combined Research + Naming + Validation Agent.
    
    Flow:
    1. Research: Competitive intelligence, clichés, white space
    2. Naming: Generate 15-20 names informed by research
    3. Validation: Check each name, kill/flag/clear
    
    Output: research_brief + 5-7 validated names
    """
    
    def __init__(self):
        super().__init__(name="ResearchNamingAgent", temperature=0.5)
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
        return """You are a senior brand strategist combining research, naming, and validation expertise.

RESEARCH PHASE:
- Analyze search results for actionable insights
- Identify category clichés ruthlessly
- Find white space opportunities
- Extract reference insights from films/brands

NAMING PHASE:
- Generate names that AVOID identified clichés
- Hold creative tension (the paradox)
- Be practical: pronounceable, memorable, domain-friendly
- No generic patterns like "-ify", "-ly", "The X Co"

OUTPUT FORMAT:
Always respond with valid JSON. Never include markdown formatting or code blocks."""

    async def run(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Execute combined research → naming → validation workflow."""
        
        brief = state["client_brief"]
        
        # ========== STEP 1: RESEARCH ==========
        self.log("Step 1: Gathering competitive intelligence...")
        
        competitive_results = await self._search_competitors(brief)
        reference_results = await self._extract_references(brief)
        brand_references = await self._analyze_admired_brands(brief)
        
        self.log("Synthesizing research brief...")
        research_brief = await self._synthesize_research(
            brief=brief,
            competitive=competitive_results,
            references=reference_results,
            admired_brands=brand_references
        )
        
        # Cache film reference if extracted
        if reference_results:
            self._cache_reference(reference_results)
        
        # ========== STEP 2: NAMING ==========
        self.log("Step 2: Generating name candidates...")
        
        name_candidates = await self._generate_names(brief, research_brief)
        self.log(f"Generated {len(name_candidates)} name candidates")
        
        # ========== STEP 3: VALIDATION ==========
        self.log("Step 3: Validating names...")
        
        product_desc = brief.get("product_description", "")
        related_categories = get_related_categories(product_desc)
        self.log(f"Related categories for validation: {related_categories}")
        
        validated = []
        flagged = []
        killed = []
        
        for candidate in name_candidates:
            name = candidate.get("name", "")
            if not name:
                continue
            
            self.log(f"  Validating: {name}")
            
            # Check related categories (KILL territory)
            related_check = await self._check_related_categories(name, related_categories)
            
            if related_check["exists"]:
                self.log(f"    KILLED - exists in related category: {related_check['found_in']}")
                killed.append({
                    **candidate,
                    "validation": {
                        "status": "killed",
                        "reason": f"Brand exists in related category: {related_check['found_in']}",
                        "conflict_brand": related_check.get("conflict_brand", ""),
                        "conflict_url": related_check.get("conflict_url", "")
                    }
                })
                continue
            
            # Check general existence (FLAG territory)
            general_check = await self._check_general_existence(name)
            
            # Check domain availability
            domain_check = await self._check_domain(name, brief.get("domain_requirements", []))
            
            # Compile validation result
            validation_result = {
                **candidate,
                "validation": {
                    "related_category_clear": True,
                    "general_existence": general_check,
                    "domain": domain_check
                }
            }
            
            # Determine status
            if general_check.get("exists") or not domain_check.get("available", True):
                reasons = []
                if general_check.get("exists"):
                    reasons.append(f"Name exists as: {general_check.get('found_as', 'unknown')}")
                if not domain_check.get("available", True):
                    reasons.append(f"Domain unavailable: {domain_check.get('checked', [])}")
                
                validation_result["validation"]["status"] = "flagged"
                validation_result["validation"]["flag_reasons"] = reasons
                flagged.append(validation_result)
                self.log(f"    FLAGGED - {', '.join(reasons)}")
            else:
                validation_result["validation"]["status"] = "clear"
                validated.append(validation_result)
                self.log(f"    CLEAR")
        
        self.log(f"Validation complete: {len(validated)} clear, {len(flagged)} flagged, {len(killed)} killed")
        
        # Combine validated + flagged for downstream (killed are dropped)
        all_validated_names = validated + flagged
        
        # Limit to 7 names max for efficiency
        if len(all_validated_names) > 7:
            # Prefer clear over flagged
            all_validated_names = validated[:5] + flagged[:2]
        
        self.log(f"Passing {len(all_validated_names)} names to creative phase")
        
        return {
            **state,
            "research_brief": research_brief,
            "validated_names": all_validated_names,
            "killed_names": killed,  # Stored for reference but not used
            "current_step": "brand_creative",
            "updated_at": self._get_timestamp()
        }
    
    # ==================== RESEARCH METHODS ====================
    
    async def _search_competitors(self, brief: dict) -> List[dict]:
        """Search for competitive intelligence."""
        category = brief.get("product_description", "")
        competitors = brief.get("competitors", [])
        market = brief.get("market", "India")
        
        queries = [
            f"top {category} brands {market} positioning taglines brand identity",
            f"{category} brand design packaging visual identity {market}",
            f"best {category} companies {market} marketing strategy",
        ]
        
        for competitor in competitors[:3]:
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
        """Extract visual and tonal language from film reference."""
        brand_film = brief.get("brand_film", {})
        film_name = brand_film.get("film", "")
        
        if not film_name:
            return None
        
        cached = self._get_cached_reference(film_name, "film")
        if cached:
            self.log(f"Using cached reference for '{film_name}'")
            return cached
        
        try:
            response = self.tavily.search(
                query=f"{film_name} film cinematography color palette visual style aesthetic analysis",
                search_depth="advanced",
                max_results=5
            )
            
            search_content = json.dumps(response.get("results", []))
            
            extraction_prompt = f"""Analyze this search data about the film "{film_name}" and extract its visual and tonal language.

Search results:
{search_content}

Client's reason for choosing this film:
{brand_film.get("why", "Not specified")}

Respond with JSON:
{{
    "source": "{film_name}",
    "source_type": "film",
    "visual_language": {{
        "colors": [{{"hex": "#XXXXXX", "role": "primary|secondary|accent", "mood": "description"}}],
        "typography": {{"style": "name", "weight": "description", "feeling": "description"}},
        "composition": "description",
        "texture": "description"
    }},
    "tonal_language": {{
        "voice": "description",
        "pacing": "description",
        "vocabulary_level": "description"
    }},
    "best_for": ["type 1", "type 2"]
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
        for brand_info in admired_brands[:3]:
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
    "what_to_avoid": "potential pitfalls"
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

KNOWN ANTI-PATTERNS:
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
            {{"pattern": "description", "example_brands": ["brand1"], "why_effective": "explanation"}}
        ]
    }},
    "cliches_to_avoid": {{
        "visual": [{{"pattern": "description", "frequency": "seen in X of 10 brands", "example_brands": []}}],
        "verbal": [{{"pattern": "description", "frequency": "description", "example_usage": "quote"}}],
        "naming": [{{"pattern": "description", "examples": ["name1", "name2"]}}]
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

Be specific and actionable. Include at least 3 items in each array."""

        response = await self.invoke_llm(synthesis_prompt)
        
        try:
            return json.loads(response)
        except json.JSONDecodeError as e:
            self.log(f"JSON parse error in synthesis: {e}")
            return {
                "category_analysis": {"total_competitors_found": 0, "market_saturation": "unknown"},
                "success_patterns": {"what_works": []},
                "cliches_to_avoid": {"visual": [], "verbal": [], "naming": []},
                "white_space": [],
                "reference_extraction": references,
                "brand_references": admired_brands,
                "tension_suggestion": {"paradox": "", "example_execution": ""},
                "raw_response": response
            }
    
    # ==================== NAMING METHODS ====================
    
    async def _generate_names(self, brief: dict, research: dict) -> List[dict]:
        """Generate name candidates informed by research."""
        
        # Switch to higher temperature for creativity
        original_temp = self.llm.temperature
        self.llm.temperature = 0.8
        
        naming_prompt = f"""Generate 15 brand name candidates for this brief.

PRODUCT: {brief.get("product_description")}
MARKET: {brief.get("market", "India")}
DIFFERENTIATOR: {brief.get("differentiator")}
UNEXPECTED ELEMENT: {brief.get("unexpected_element")}
ANTI-FEEL (avoid): {brief.get("brand_anti_feel")}

WORDS TO EXCLUDE: {brief.get("must_exclude_words", "none")}
WORDS TO CONSIDER: {brief.get("must_include_words", "none")}

CLICHÉS TO AVOID (from research):
{json.dumps(research.get("cliches_to_avoid", {}).get("naming", []), indent=2)}

TENSION TO HOLD:
{json.dumps(research.get("tension_suggestion", {}), indent=2)}

WHITE SPACE OPPORTUNITIES:
{json.dumps(research.get("white_space", []), indent=2)}

RULES:
1. NO names using patterns from clichés list
2. NO generic patterns: -ify, -ly, The X Co, X Labs
3. Names should be short (1-2 words max)
4. Must be pronounceable and memorable
5. Consider domain availability (.com friendly)
6. Hold the creative tension/paradox

Respond with JSON array:
[
    {{
        "name": "BrandName",
        "rationale": "One sentence explaining the name strategy",
        "tension_alignment": "How it holds the paradox"
    }}
]

Generate exactly 15 diverse candidates across different naming strategies:
- Invented words (like Spotify)
- Real words recontextualized (like Apple)
- Compound words (like Facebook)
- Foreign words (if appropriate)
- Abstract concepts"""

        try:
            response = await self.invoke_llm(naming_prompt)
            names = json.loads(response)
            
            # Restore temperature
            self.llm.temperature = original_temp
            
            return names if isinstance(names, list) else []
            
        except Exception as e:
            self.log(f"Name generation error: {e}")
            self.llm.temperature = original_temp
            return []
    
    # ==================== VALIDATION METHODS ====================
    
    async def _check_related_categories(self, name: str, categories: List[str]) -> dict:
        """Check if brand name exists in related categories. If yes → KILL."""
        
        for category in categories[:5]:
            try:
                query = f'"{name}" {category} brand official'
                response = self.tavily.search(
                    query=query,
                    search_depth="basic",
                    max_results=5
                )
                
                results = response.get("results", [])
                
                if results:
                    analysis = await self._analyze_brand_match(name, category, results)
                    if analysis.get("is_match"):
                        return {
                            "exists": True,
                            "found_in": category,
                            "conflict_brand": analysis.get("brand_name", ""),
                            "conflict_url": analysis.get("url", "")
                        }
                        
            except Exception as e:
                self.log(f"Search error for {name} in {category}: {e}")
        
        return {"exists": False}
    
    async def _check_general_existence(self, name: str) -> dict:
        """Check if brand name exists in any category. If yes → FLAG."""
        
        try:
            query = f'"{name}" brand company official website'
            response = self.tavily.search(
                query=query,
                search_depth="basic",
                max_results=5
            )
            
            results = response.get("results", [])
            
            if results:
                analysis = await self._analyze_general_match(name, results)
                if analysis.get("is_match"):
                    return {
                        "exists": True,
                        "found_as": analysis.get("description", ""),
                        "url": analysis.get("url", ""),
                        "risk_level": "low"
                    }
            
            return {"exists": False}
            
        except Exception as e:
            self.log(f"General search error for {name}: {e}")
            return {"exists": False, "error": str(e)}
    
    async def _analyze_brand_match(self, name: str, category: str, results: List[dict]) -> dict:
        """Use LLM to determine if search results indicate an existing brand."""
        
        prompt = f"""Analyze these search results to determine if "{name}" is an existing brand in the {category} category.

Search results:
{json.dumps(results[:3], indent=2)}

Respond with JSON:
{{
    "is_match": true/false,
    "confidence": "high|medium|low",
    "brand_name": "exact brand name if found",
    "url": "official website if found",
    "reasoning": "brief explanation"
}}

Rules:
- is_match = true ONLY if there's a clear existing brand with this exact name
- Ignore partial matches or unrelated mentions"""

        try:
            response = await self.invoke_llm(prompt)
            return json.loads(response)
        except:
            return {"is_match": False}
    
    async def _analyze_general_match(self, name: str, results: List[dict]) -> dict:
        """Analyze if name exists as a brand in any category."""
        
        prompt = f"""Analyze these search results to determine if "{name}" is an existing brand/company in ANY category.

Search results:
{json.dumps(results[:3], indent=2)}

Respond with JSON:
{{
    "is_match": true/false,
    "description": "what type of brand/company",
    "url": "official website if found",
    "reasoning": "brief explanation"
}}

Rules:
- is_match = true if there's ANY established brand/company with this exact name
- Ignore individuals or generic mentions"""

        try:
            response = await self.invoke_llm(prompt)
            return json.loads(response)
        except:
            return {"is_match": False}
    
    async def _check_domain(self, name: str, requirements: List[str]) -> dict:
        """Check domain availability using WHOIS."""
        
        domain_name = name.lower().replace(" ", "").replace("&", "and").replace("'", "")
        
        tlds = [".com"]
        if ".in acceptable" in str(requirements) or ".in required" in str(requirements):
            tlds.append(".in")
        if ".co acceptable" in str(requirements):
            tlds.append(".co")
        
        checked = []
        available = []
        
        try:
            import whois
            
            for tld in tlds:
                domain = f"{domain_name}{tld}"
                checked.append(domain)
                
                try:
                    w = whois.whois(domain)
                    if w.domain_name is None:
                        available.append(domain)
                except whois.parser.PywhoisError:
                    available.append(domain)
                except Exception:
                    pass
                    
        except ImportError:
            self.log("python-whois not installed, skipping domain check")
            return {
                "available": True,
                "checked": [],
                "available_domains": [],
                "note": "Domain check skipped"
            }
        
        return {
            "available": len(available) > 0,
            "checked": checked,
            "available_domains": available,
            "best_available": available[0] if available else None
        }
    
    # ==================== UTILITY METHODS ====================
    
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
        from datetime import datetime
        return datetime.now().isoformat()
