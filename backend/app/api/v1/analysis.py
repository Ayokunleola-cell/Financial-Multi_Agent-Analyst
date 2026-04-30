
from fastapi import APIRouter, HTTPException, Depends
from app.agents.analysis import analysis_agent
from pydantic import BaseModel
from datetime import datetime

router = APIRouter()

class AnalysisRequest(BaseModel):
    focus_area: str = "general"

class AnalysisResponse(BaseModel):
    report: str
    generated_at: str

@router.post("/generate", response_model=AnalysisResponse)
async def generate_deep_analysis(request: AnalysisRequest):
    """
    Trigger the Analysis Agent to generate a deep report using Claude.
    """
    try:
        # In a real app, pass user context or filters here
        report = await analysis_agent.generate_deep_report(focus_area=request.focus_area)
        
        return {
            "report": report,
            "generated_at": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
