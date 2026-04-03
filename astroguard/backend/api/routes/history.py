from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from core.database import get_db, Assessment

router = APIRouter()


@router.get("")
async def get_history(limit: int = 20, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Assessment).order_by(desc(Assessment.created_at)).limit(limit)
    )
    assessments = result.scalars().all()
    return [
        {
            "id": a.id,
            "mission_name": a.mission_name,
            "orbit_type": a.orbit_type,
            "altitude_km": a.altitude_km,
            "overall_risk": a.overall_risk,
            "confidence": a.confidence,
            "created_at": a.created_at.isoformat(),
        }
        for a in assessments
    ]


@router.get("/{assessment_id}")
async def get_assessment(assessment_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Assessment).where(Assessment.id == assessment_id)
    )
    a = result.scalar_one_or_none()
    if not a:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Assessment not found")
    return {
        "id": a.id,
        "mission_name": a.mission_name,
        "orbit_type": a.orbit_type,
        "altitude_km": a.altitude_km,
        "overall_risk": a.overall_risk,
        "risk_scores": a.risk_scores,
        "advisory": a.advisory,
        "citations": a.citations,
        "confidence": a.confidence,
        "agent_trace": a.agent_trace,
        "created_at": a.created_at.isoformat(),
    }
