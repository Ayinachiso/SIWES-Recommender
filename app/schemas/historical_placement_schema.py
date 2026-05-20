"""
Pydantic schemas for the admin historical-placement endpoints.

The admin imports Google Forms CSV exports through one endpoint:

    POST /admin/historical-placements/import-csv

The frontend reads the file as text and POSTs the contents in a JSON body.
We deliberately avoid multipart/form-data here so we don't have to bring in
the python-multipart dependency just for one feature.
"""

from typing import List, Optional

from pydantic import BaseModel, Field


class CSVImportRequest(BaseModel):
    """Body for the CSV import endpoint."""

    csv_text: str = Field(min_length=10)
    # Whether to replace any rows imported from the SAME csv (matched by
    # submission timestamp + email if present). Defaults to False , the
    # importer just appends. If the admin re-uploads the same Google Form
    # export by accident, they can flip this on to dedupe instead.
    replace_duplicates: bool = False


class CSVImportRowError(BaseModel):
    """One row that the importer couldn't or didn't ingest."""

    row_index: int                     # 1-based, matches what's in the CSV (after the header)
    reason: str                        # plain-English explanation, suitable for the UI
    raw: Optional[dict] = None         # the raw parsed dict, helps the admin diagnose


class CSVImportResponse(BaseModel):
    """What the endpoint returns when an import finishes."""

    message: str
    inserted: int
    skipped: int
    warnings: List[CSVImportRowError] = []
    errors: List[CSVImportRowError] = []
    # Quick summary the UI can show in a banner without computing it itself.
    total_rows_seen: int
    success_label_inserted: int        # how many of the inserted rows were labelled successful
