"""CXO executive assistant endpoints"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.user import User
from app.api.dependencies import get_current_user
from pydantic import BaseModel
from typing import List, Dict, Any, Optional

router = APIRouter()


class CXOQueryRequest(BaseModel):
    query: str
    context: Optional[Dict[str, Any]] = None


class CXOQueryResponse(BaseModel):
    task_id: str
    status: str
    message: str


class CXOResultResponse(BaseModel):
    summary: str
    recommendations: List[str]
    evidence_links: List[Dict[str, str]]
    confidence_score: float
    created_at: str


@router.post("/query", response_model=CXOQueryResponse)
def submit_cxo_query(
    request: CXOQueryRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Submit an executive query to the CXO agent

    Example queries:
    - "What are the top performing products this quarter?"
    - "Why are Amazon listings underperforming?"
    - "What should I prioritize this week?"
    """
    # Trigger CXO agent workflow
    from app.tasks.cxo_tasks import process_cxo_query_task
    task = process_cxo_query_task.delay(
        query=request.query,
        user_id=str(current_user.id),
        context=request.context or {}
    )

    return CXOQueryResponse(
        task_id=task.id,
        status="processing",
        message="CXO query submitted successfully"
    )


@router.get("/{task_id}", response_model=CXOResultResponse)
def get_cxo_result(
    task_id: str,
    current_user: User = Depends(get_current_user)
):
    """Get CXO query result"""
    from app.tasks.celery_app import celery_app
    from celery.result import AsyncResult

    task_result = AsyncResult(task_id, app=celery_app)

    if not task_result.ready():
        raise HTTPException(status_code=202, detail="Query still processing")

    if task_result.failed():
        raise HTTPException(status_code=500, detail="Query processing failed")

    result = task_result.result

    return CXOResultResponse(**result)


@router.post("/brief", response_model=CXOResultResponse)
def get_executive_brief(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get a comprehensive executive brief (synchronous version for demo)

    This aggregates insights from all domain agents and provides
    high-level recommendations for executives.
    """
    from app.workflows.cxo_workflow import generate_executive_brief

    try:
        result = generate_executive_brief(str(current_user.id), db)
        return CXOResultResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Brief generation failed: {str(e)}")
