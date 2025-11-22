"""Listing generation endpoints"""
from fastapi import APIRouter, Depends, HTTPException, Path
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.user import User
from app.models.shop import Shop
from app.models.listing_output import ListingOutput, Marketplace, OutputFormat
from app.api.dependencies import get_current_user
from pydantic import BaseModel
from typing import List

router = APIRouter()


class GenerateListingRequest(BaseModel):
    product_ids: List[str]
    marketplace: Marketplace
    format: OutputFormat = OutputFormat.CSV


class ListingResponse(BaseModel):
    id: str
    marketplace: str
    format: str
    status: str
    s3_key: str = None
    download_url: str = None

    class Config:
        from_attributes = True


@router.post("/generate")
def generate_listing(
    shop_id: str = Path(...),
    request: GenerateListingRequest = ...,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Generate marketplace listing file"""
    # Verify shop access
    shop = db.query(Shop).filter(
        Shop.id == shop_id,
        Shop.owner_user_id == current_user.id
    ).first()

    if not shop:
        raise HTTPException(status_code=404, detail="Shop not found")

    # Create listing output record
    listing_output = ListingOutput(
        shop_id=shop_id,
        marketplace=request.marketplace,
        format=request.format,
        meta={"product_ids": request.product_ids, "product_count": len(request.product_ids)}
    )
    db.add(listing_output)
    db.commit()
    db.refresh(listing_output)

    # Trigger generation task
    from app.tasks.listing_tasks import generate_listing_file_task
    task = generate_listing_file_task.delay(str(listing_output.id), request.product_ids)

    return {
        "listing_id": str(listing_output.id),
        "task_id": task.id,
        "status": "pending",
        "message": "Listing generation initiated"
    }


@router.get("/{listing_id}", response_model=ListingResponse)
def get_listing(
    shop_id: str = Path(...),
    listing_id: str = Path(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get listing details and download URL"""
    # Verify shop access
    shop = db.query(Shop).filter(
        Shop.id == shop_id,
        Shop.owner_user_id == current_user.id
    ).first()

    if not shop:
        raise HTTPException(status_code=404, detail="Shop not found")

    # Get listing output
    listing = db.query(ListingOutput).filter(
        ListingOutput.id == listing_id,
        ListingOutput.shop_id == shop_id
    ).first()

    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")

    # Generate presigned URL if ready
    download_url = None
    if listing.status == "ready" and listing.s3_key:
        from app.services.storage import get_presigned_url
        download_url = get_presigned_url(listing.s3_key)

    return ListingResponse(
        id=str(listing.id),
        marketplace=listing.marketplace.value,
        format=listing.format.value,
        status=listing.status.value,
        s3_key=listing.s3_key,
        download_url=download_url
    )
