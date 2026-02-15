# AI Marketing Agency

An AI-powered marketing agency system for Vantage Point. The system augments human creative teams by handling research, first-draft generation, and iteration assistance — while keeping final creative judgment with humans.

**Core Principle:** AI does research + validation + informed first drafts. Humans add the creative spark and final approval. Client never sees raw AI output.

## Architecture (3-Agent System)

```
┌─────────────────────────────────────────────────────────────┐
│           AGENT 1: RESEARCH + NAMING + VALIDATION            │
│                                                              │
│  • Competitive intelligence (Tavily search)                  │
│  • Clichés to avoid, white space opportunities               │
│  • Film/brand reference extraction                           │
│  • Generate 15+ name candidates                              │
│  • Validate each: KILL (trademark conflict) / FLAG / CLEAR   │
│                                                              │
│  OUTPUT: research_brief + 5-7 validated names                │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│              AGENT 2: CONTENT + DESIGN                       │
│                   (validated names only)                     │
│                                                              │
│  • 3 taglines per validated name                             │
│  • Brand story (100-150 words)                               │
│  • Voice guidelines                                          │
│  • Color palette (hex codes)                                 │
│  • Typography recommendations                                │
│  • Moodboard direction                                       │
│  • Logomark concept briefs (TEXT ONLY)                       │
│                                                              │
│  OUTPUT: complete brand package                              │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
                    ╔═══════════════════╗
                    ║   HUMAN GATE      ║
                    ║  (configurable)   ║
                    ║                   ║
                    ║  CD Dashboard:    ║
                    ║  • View/Edit      ║
                    ║  • Approve/Kill   ║
                    ╚═══════════════════╝
                              │
                       (Only approved)
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│              AGENT 3: ACCOUNT MANAGER                        │
│                   (client-facing)                            │
│                                                              │
│  • Package approved work for presentation                    │
│  • Explain rationale                                         │
│  • Handle client questions                                   │
│  • NEVER shows unapproved work                               │
└─────────────────────────────────────────────────────────────┘
```

## Why 3 Agents?

| Old Flow (6 agents) | New Flow (3 agents) | Benefit |
|---------------------|---------------------|---------|
| Research Agent | Agent 1 (combined) | Context stays hot |
| Content Agent (all names) | ↓ | No wasted work |
| Design Agent (all names) | ↓ | on killed names |
| Validation Agent | ↓ | |
| CD Dashboard | Human Gate | Configurable |
| Account Manager | Agent 2 + 3 | Efficient |

**Token savings:** Zero creative work (taglines, stories, moodboards) wasted on names that fail validation.

## Quick Start

### 1. Prerequisites

- Python 3.10+
- API Keys:
  - Anthropic (Claude) - Required
  - Tavily - Required for research

### 2. Setup

```bash
cd ai-marketing-agency

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: .\venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Setup environment variables
cp .env.example .env
# Edit .env with your API keys
```

### 3. Configure API Keys

Edit `.env`:
```
ANTHROPIC_API_KEY=your_key_here
TAVILY_API_KEY=your_key_here
```

### 4. Test the Workflow

```bash
# Full workflow with human gate (pauses for approval)
python tests/test_workflow.py chai_brand

# Full workflow without human gate (straight through, for testing)
python tests/test_workflow.py chai_brand --no-approval

# Test with approval and resume
python tests/test_workflow.py chai_brand --resume

# Test all sample briefs
python tests/test_workflow.py all --no-approval
```

## Project Structure

```
ai-marketing-agency/
├── agents/
│   ├── __init__.py
│   ├── base_agent.py              # Base class for all agents
│   ├── research_naming_agent.py   # Agent 1: Research + Naming + Validation
│   ├── brand_creative_agent.py    # Agent 2: Content + Design
│   └── account_manager_agent.py   # Agent 3: Client-facing
├── dashboard/                      # CD Dashboard (Phase F)
├── docs/
│   ├── CLIENT_BRIEF_QUESTIONNAIRE.md  # Client-facing form
│   └── client_brief_template.json     # JSON template for briefs
├── reference_library/
│   ├── films/                     # Cached film references
│   └── brands/                    # Cached brand references
├── data/
│   ├── anti_patterns.json         # Seed data for clichés
│   └── checkpoints.db             # LangGraph state persistence
├── tests/
│   └── test_workflow.py           # Full workflow tests
├── config.py                      # Configuration management
├── state.py                       # LangGraph state definitions
├── graph.py                       # Main LangGraph workflow
├── requirements.txt
└── README.md
```

## Human Gate (Configurable)

The workflow can pause for Creative Director approval:

```python
from graph import run_workflow, resume_workflow
import asyncio

# WITH human gate (production)
thread_id, state = asyncio.run(run_workflow(brief, require_approval=True))
# Workflow pauses... CD reviews in dashboard...
asyncio.run(resume_workflow(thread_id, cd_edits))

# WITHOUT human gate (testing)
thread_id, state = asyncio.run(run_workflow(brief, require_approval=False))
# Runs straight through
```

## Sample Briefs

Three test briefs are included in `tests/test_workflow.py`:

1. **chai_brand** - Premium chai tea (default)
2. **skincare_brand** - Men's skincare
3. **furniture_brand** - Sustainable furniture

## Development Phases

### Phase A: Research + Naming + Validation ✅
- [x] Combined ResearchNamingAgent
- [x] Competitive research (Tavily)
- [x] Name generation (informed by research)
- [x] Validation (category check, domain check)

### Phase B: Content + Design ✅
- [x] Combined BrandCreativeAgent
- [x] Taglines, brand story, voice
- [x] Colors, typography, moodboard direction
- [x] Logomark concept briefs (text only)

### Phase C: LangGraph Integration ✅
- [x] 3-node workflow
- [x] Configurable human gate
- [x] State persistence (SQLite)

### Phase D: CD Dashboard (Next)
- [ ] Streamlit dashboard
- [ ] View research + brand package
- [ ] Edit content in place
- [ ] Approve/Kill actions

### Phase E: Account Manager
- [ ] Client presentation formatting
- [ ] Q&A handling

## Key Design Decisions

1. **3 agents instead of 6** - Efficient, context stays hot
2. **Validate before creative** - No wasted tokens on killed names
3. **Human gate configurable** - ON for production, OFF for testing
4. **Logomarks as text briefs** - Humans create actual logos
5. **Reference library grows organically** - Cached when researched

---

**Document Version:** 3.0 (3-Agent Architecture)  
**Current Phase:** Ready for testing
