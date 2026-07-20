from fastapi import APIRouter
from app.pipeline.tasks import run_learning_pipeline

router = APIRouter()

@router.post("/pipeline/trigger")
async def trigger_pipeline():
    """Manually trigger the learning pipeline to run immediately."""
    result = await run_learning_pipeline()
    return {
        "status": "accepted", 
        "pipeline_results": result
    }
