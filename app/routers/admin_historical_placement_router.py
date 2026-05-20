"""
Admin endpoint for ingesting Google Forms CSV exports into the
historical_placements table.

The frontend reads the CSV file as text in the browser and POSTs the
contents in a JSON body , no multipart upload, so we avoid the
python-multipart dependency. The endpoint is admin-only.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.models.user import User
from app.schemas.historical_placement_schema import (
    CSVImportRequest, CSVImportResponse,
)
from app.services.auth_guard import get_current_admin
from app.services.historical_placement_import_service import import_historical_csv


router = APIRouter(prefix="/admin/historical-placements", tags=["Admin / Historical Placements"])


@router.post("/import-csv", response_model=CSVImportResponse)
def import_csv_endpoint(
    request: CSVImportRequest,
    db: Session = Depends(get_db),
    _admin: User = Depends(get_current_admin),
):
    """Ingest a Google Forms CSV export."""
    try:
        return import_historical_csv(
            db,
            request.csv_text,
            replace_duplicates=request.replace_duplicates,
        )
    except ValueError as exc:
        # Friendly errors from the importer come back as ValueError.
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )
