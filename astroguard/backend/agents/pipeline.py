"""
AstroGuard Multi-Agent Pipeline using LangGraph.

Agents:
  1. Planner      — decomposes the mission assessment task
  2. Retriever    — hybrid RAG over space weather knowledge base
  3. Solar Analyst — interprets current NOAA/NASA data
  4. Risk Assessor — scores 5 risk dimensions
  5. Synthesizer  — produces final advisory with citations
"""
from __future__ import annotations
import json
from datetime import datetime
from typing import TypedDict, Annotated
import operator

from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import StateGraph, END
import structlog

from core.config import settings
from core.rag import HybridRAG

logger = structlog.get_logger()


# ─── State ────────────────────────────────────────────────────────────────────

class AgentState(TypedDict):
    # Inputs
    mission_name: str
    orbit_type: str
    altitude_km: float
    inclination_deg: float
    spacecraft_type: str
    notes: str

    # Live data
    solar_data: dict

    # Agent outputs (append-only, mergeable)
    messages: Annotated[list, operator.add]
    agent_trace: Annotated[list[str], operator.add]
    
    # Other agent outputs
    retrieval_context: list[dict]
    solar_analysis: str
    risk_scores: dict
    citations: list[dict]
    plan: str

    # Final output
    advisory: str
    overall_risk: str
    confidence: float


# ─── LLM setup ───────────────────────────────────────────────────────────────

def get_llm(temperature: float = 0.1) -> ChatGroq:
    return ChatGroq(
        api_key=settings.groq_api_key,
        model=settings.groq_model,
        temperature=temperature,
        max_tokens=2048,
    )


# ─── Agent 1: Planner ─────────────────────────────────────────────────────────

PLANNER_SYSTEM = """You are a mission planning specialist for satellite operations.
Given a mission profile and current space weather summary, decompose the risk assessment
into 3–5 specific analysis subtasks.

Output a JSON object with:
- subtasks: list of strings
- priority_risks: list of risk categories (radiation, drag, comms, navigation, power)
- retrieval_queries: list of 3 search queries for the knowledge base

Respond ONLY with valid JSON, no preamble."""


async def planner_agent(state: AgentState) -> AgentState:
    logger.info("agent.planner.start")
    llm = get_llm()

    sw = state["solar_data"]
    kp = sw.get("kp_index", {}).get("kp", 0)
    flare = sw.get("xray_flux", {}).get("flare_class", "A")
    speed = sw.get("solar_wind", {}).get("speed", 400)

    prompt = f"""Mission: {state['mission_name']}, {state['orbit_type']} @ {state['altitude_km']}km, {state['inclination_deg']}°, {state['spacecraft_type']}
Space Weather: Kp {kp}, {flare}-class flare, {speed}km/s wind, {len(sw.get('alerts', []))} alerts, {len(sw.get('cme_events', []))} CMEs
Notes: {state['notes'] if state['notes'] else 'None'}
Decompose into retrieval queries and risk categories."""

    response = await llm.ainvoke([
        SystemMessage(content=PLANNER_SYSTEM),
        HumanMessage(content=prompt),
    ])

    try:
        plan_data = json.loads(response.content)
    except json.JSONDecodeError:
        plan_data = {
            "subtasks": ["Assess radiation risk", "Assess drag", "Assess communications"],
            "priority_risks": ["radiation", "drag", "comms"],
            "retrieval_queries": [
                f"solar flare {flare} class satellite impact",
                f"geomagnetic storm Kp {kp} satellite operations",
                f"{state['orbit_type']} orbit space weather effects",
            ],
        }

    return {
        "plan": json.dumps(plan_data),
        "agent_trace": ["planner"],
        "messages": [AIMessage(content=f"[Planner] Decomposed task")],
    }


# ─── Agent 2: Retriever ───────────────────────────────────────────────────────

async def retriever_agent(state: AgentState, db=None) -> AgentState:
    logger.info("agent.retriever.start")

    plan = json.loads(state.get("plan", "{}"))
    queries = plan.get("retrieval_queries", [
        f"space weather {state['orbit_type']} orbit effects",
        "solar flare satellite radiation",
        "geomagnetic storm spacecraft operations",
    ])

    all_results = []
    if db:
        rag = HybridRAG(db)
        seen_ids = set()
        for query in queries[:3]:
            try:
                results = await rag.retrieve(query)
                for r in results:
                    if r["id"] not in seen_ids:
                        seen_ids.add(r["id"])
                        all_results.append(r)
            except Exception as e:
                logger.warning("retriever.query_failed", query=query, error=str(e))
                # Continue with other queries if one fails
                continue

    # Sort by rrf_score descending
    all_results.sort(key=lambda x: x.get("rrf_score", 0), reverse=True)
    top_results = all_results[:8]

    citations = [
        {"title": r["title"], "source": r["source"], "excerpt": r["content"][:300]}
        for r in top_results
    ]

    return {
        "retrieval_context": top_results,
        "citations": citations,
        "agent_trace": ["retriever"],
        "messages": [AIMessage(content=f"[Retriever] Retrieved {len(top_results)} docs")],
    }


# ─── Agent 3: Solar Analyst ───────────────────────────────────────────────────

SOLAR_ANALYST_SYSTEM = """You are an expert solar physicist and space weather analyst.
Interpret the provided real-time NOAA/NASA data and produce a clear technical analysis
of current space weather conditions and their immediate trajectory.

Be specific: cite exact values, classify storm levels (G-scale, S-scale, R-scale),
and project the next 24–72 hour outlook. Write 3–4 dense, technical paragraphs."""


async def solar_analyst_agent(state: AgentState) -> AgentState:
    logger.info("agent.solar_analyst.start")
    llm = get_llm(temperature=0.05)
    sw = state["solar_data"]

    data_summary = f"""Kp: {sw.get('kp_index', {}).get('kp', 0)} | Flare: {sw.get('xray_flux', {}).get('flare_class', 'A')} | Wind: {sw.get('solar_wind', {}).get('speed', 400)}km/s | Alerts: {len(sw.get('alerts', []))} | CMEs: {len(sw.get('cme_events', []))}"""

    response = await llm.ainvoke([
        SystemMessage(content=SOLAR_ANALYST_SYSTEM),
        HumanMessage(content=f"Analyze: {data_summary}. Provide 2-3 sentences on current conditions and outlook."),
    ])

    return {
        "solar_analysis": response.content,
        "agent_trace": ["solar_analyst"],
        "messages": [AIMessage(content=f"[Solar Analyst] Complete")],
    }


# ─── Agent 4: Risk Assessor ───────────────────────────────────────────────────

RISK_ASSESSOR_SYSTEM = """You are a spacecraft systems engineer specializing in space weather risk.
Assess mission risk across exactly 5 dimensions based on mission profile and current conditions.

Output a JSON object:
{
  "radiation": {"score": 0-10, "level": "low|moderate|high|critical", "rationale": "..."},
  "atmospheric_drag": {"score": 0-10, "level": "...", "rationale": "..."},
  "communications": {"score": 0-10, "level": "...", "rationale": "..."},
  "navigation_gps": {"score": 0-10, "level": "...", "rationale": "..."},
  "power_systems": {"score": 0-10, "level": "...", "rationale": "..."},
  "overall_score": 0-10,
  "overall_level": "low|moderate|high|critical",
  "immediate_actions": ["action 1", "action 2", "action 3"]
}

Respond ONLY with valid JSON."""


async def risk_assessor_agent(state: AgentState) -> AgentState:
    logger.info("agent.risk_assessor.start")
    llm = get_llm(temperature=0.05)

    # Include only top 2 docs, truncate to 150 chars each to reduce token usage
    context_text = "\n\n".join([
        f"[{r['doc_type'].upper()}] {r['title']}: {r['content'][:150]}"
        for r in state.get("retrieval_context", [])[:2]
    ])

    prompt = f"""Mission: {state['mission_name']} | {state['orbit_type']} @ {state['altitude_km']}km, {state['inclination_deg']}°

Space Weather: {state.get('solar_analysis', 'Monitor conditions')[:300]}
Context: {context_text if context_text else 'None'}

Score 5 risks (radiation, drag, comms, nav, power) as 0-10 with level + rationale. JSON only."""

    response = await llm.ainvoke([
        SystemMessage(content=RISK_ASSESSOR_SYSTEM),
        HumanMessage(content=prompt),
    ])

    try:
        # Strip markdown fences if present
        content = response.content.strip()
        if content.startswith("```"):
            content = content.split("```")[1]
            if content.startswith("json"):
                content = content[4:]
        risk_scores = json.loads(content)
    except json.JSONDecodeError:
        risk_scores = {
            "radiation": {"score": 5, "level": "moderate", "rationale": "Unable to parse"},
            "atmospheric_drag": {"score": 3, "level": "low", "rationale": "Unable to parse"},
            "communications": {"score": 4, "level": "moderate", "rationale": "Unable to parse"},
            "navigation_gps": {"score": 4, "level": "moderate", "rationale": "Unable to parse"},
            "power_systems": {"score": 3, "level": "low", "rationale": "Unable to parse"},
            "overall_score": 4,
            "overall_level": "moderate",
            "immediate_actions": ["Monitor solar activity", "Check telemetry"],
        }

    return {
        "risk_scores": risk_scores,
        "overall_risk": risk_scores.get("overall_level", "moderate"),
        "agent_trace": ["risk_assessor"],
        "messages": [AIMessage(content=f"[Risk Assessor] Complete")],
    }


# ─── Agent 5: Synthesizer ─────────────────────────────────────────────────────

SYNTHESIZER_SYSTEM = """You are a senior space operations advisor writing mission risk advisories.
Produce a comprehensive, professional mission risk advisory for satellite operators.

Structure:
1. EXECUTIVE SUMMARY (2–3 sentences, overall go/caution/no-go recommendation)
2. SPACE WEATHER SITUATION (current conditions and trajectory)
3. MISSION RISK BREAKDOWN (address each of the 5 risk dimensions)
4. OPERATIONAL RECOMMENDATIONS (specific, actionable steps)
5. MONITORING PRIORITIES (what to watch in the next 24–72 hrs)

Tone: technical, authoritative, operator-facing. Use specific numbers and thresholds.
Do NOT use generic filler. Every sentence must add operational value."""


async def synthesizer_agent(state: AgentState) -> AgentState:
    logger.info("agent.synthesizer.start")
    llm = get_llm(temperature=0.2)

    risk = state.get("risk_scores", {})
    # Trim citations to save tokens
    citations_text = "\n".join([
        f"- [{c['source']}] {c['excerpt'][:80]}"
        for c in state.get("citations", [])[:3]
    ])

    prompt = f"""Mission: {state['mission_name']} ({state['orbit_type']} @ {state['altitude_km']}km)
Weather: {state.get('solar_analysis', 'Normal')[:200]}
Risks: Radiation {risk.get('radiation', {}).get('level')}, Drag {risk.get('atmospheric_drag', {}).get('level')}, Comms {risk.get('communications', {}).get('level')}
Refs: {citations_text if citations_text else 'None'}

Write concise mission advisory: summary, weather, 5 risks, recommendations, monitoring."""

    response = await llm.ainvoke([
        SystemMessage(content=SYNTHESIZER_SYSTEM),
        HumanMessage(content=prompt),
    ])

    # Compute confidence: high confidence when data is fresh and scores are consistent
    scores = [
        risk.get("radiation", {}).get("score", 5),
        risk.get("atmospheric_drag", {}).get("score", 5),
        risk.get("communications", {}).get("score", 5),
        risk.get("navigation_gps", {}).get("score", 5),
        risk.get("power_systems", {}).get("score", 5),
    ]
    variance = float(max(scores) - min(scores))
    confidence = round(max(0.65, min(0.97, 0.95 - variance * 0.02)), 2)

    return {
        "advisory": response.content,
        "confidence": confidence,
        "agent_trace": ["synthesizer"],
        "messages": [AIMessage(content=f"[Synthesizer] Complete")],
    }


# ─── Graph ────────────────────────────────────────────────────────────────────

def build_graph(db=None):
    """Build and compile the LangGraph pipeline."""
    from langgraph.graph import START

    async def retriever_with_db(state):
        return await retriever_agent(state, db=db)

    graph = StateGraph(AgentState)

    graph.add_node("planner", planner_agent)
    graph.add_node("retriever", retriever_with_db)
    graph.add_node("solar_analyst", solar_analyst_agent)
    graph.add_node("risk_assessor", risk_assessor_agent)
    graph.add_node("synthesizer", synthesizer_agent)

    # Entry point
    graph.add_edge(START, "planner")

    # Planner fans out to retriever AND solar_analyst in parallel
    graph.add_edge("planner", "retriever")
    graph.add_edge("planner", "solar_analyst")

    # Both converge into risk_assessor
    graph.add_edge("retriever", "risk_assessor")
    graph.add_edge("solar_analyst", "risk_assessor")

    graph.add_edge("risk_assessor", "synthesizer")
    graph.add_edge("synthesizer", END)

    return graph.compile()


async def run_assessment(
    mission_name: str,
    orbit_type: str,
    altitude_km: float,
    inclination_deg: float,
    spacecraft_type: str,
    notes: str,
    solar_data: dict,
    db=None,
) -> AgentState:
    """Run the full 5-agent assessment pipeline."""
    compiled = build_graph(db)

    initial_state: AgentState = {
        "mission_name": mission_name,
        "orbit_type": orbit_type,
        "altitude_km": altitude_km,
        "inclination_deg": inclination_deg,
        "spacecraft_type": spacecraft_type,
        "notes": notes,
        "solar_data": solar_data,
        "messages": [],
        "retrieval_context": [],
        "solar_analysis": "",
        "risk_scores": {},
        "citations": [],
        "plan": "",
        "advisory": "",
        "overall_risk": "unknown",
        "confidence": 0.0,
        "agent_trace": [],
    }

    result = await compiled.ainvoke(initial_state)
    return result
