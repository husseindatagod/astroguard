from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db, Assessment
from agents.pipeline import run_assessment
from data.space_weather import space_weather_client

router = APIRouter()


class AssessmentRequest(BaseModel):
    mission_name: str = Field(..., min_length=2, max_length=200, example="Sentinel-3A")
    orbit_type: str = Field(..., example="LEO")  # LEO, MEO, GEO, HEO, SSO
    altitude_km: float = Field(..., gt=100, lt=100000, example=800)
    inclination_deg: float = Field(..., ge=0, le=180, example=98.6)
    spacecraft_type: str = Field(..., example="Earth observation satellite")
    notes: str = Field(default="", max_length=1000)


class AssessmentResponse(BaseModel):
    mission_name: str
    overall_risk: str
    confidence: float
    risk_scores: dict
    advisory: str
    citations: list
    agent_trace: list
    solar_snapshot: dict
    assessment_id: int | None = None


@router.post("/assess", response_model=AssessmentResponse)
async def create_assessment(
    req: AssessmentRequest,
    db: AsyncSession = Depends(get_db),
):
    """Run a full 5-agent mission risk assessment."""
    # Fetch live solar data
    try:
        solar_data = await space_weather_client.get_all_current()
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Cannot fetch solar data: {e}")

    # Run LangGraph pipeline
    try:
        result = await run_assessment(
            mission_name=req.mission_name,
            orbit_type=req.orbit_type,
            altitude_km=req.altitude_km,
            inclination_deg=req.inclination_deg,
            spacecraft_type=req.spacecraft_type,
            notes=req.notes,
            solar_data=solar_data,
            db=db,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Pipeline error: {e}")

    # Persist to database
    try:
        assessment = Assessment(
            mission_name=req.mission_name,
            orbit_type=req.orbit_type,
            altitude_km=req.altitude_km,
            overall_risk=result["overall_risk"],
            risk_scores=result["risk_scores"],
            advisory=result["advisory"],
            citations=result["citations"],
            confidence=result["confidence"],
            agent_trace=result["agent_trace"],
        )
        db.add(assessment)
        await db.commit()
        await db.refresh(assessment)
        assessment_id = assessment.id
    except Exception:
        assessment_id = None

    return AssessmentResponse(
        mission_name=req.mission_name,
        overall_risk=result["overall_risk"],
        confidence=result["confidence"],
        risk_scores=result["risk_scores"],
        advisory=result["advisory"],
        citations=result["citations"],
        agent_trace=result["agent_trace"],
        solar_snapshot={
            "kp": solar_data.get("kp_index", {}).get("kp"),
            "flare_class": solar_data.get("xray_flux", {}).get("flare_class"),
            "wind_speed": solar_data.get("solar_wind", {}).get("speed"),
            "alert_count": len(solar_data.get("alerts", [])),
        },
        assessment_id=assessment_id,
    )
