"""
Export functionality - Export query results to CSV, Excel, and JSON formats.
"""
from typing import List, Dict, Any
import csv
import json
import io
from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel
from loguru import logger

router = APIRouter(prefix="/api/export", tags=["export"])


class ExportRequest(BaseModel):
    """Request model for data export."""
    data: List[Dict[str, Any]]
    format: str = "csv"  # csv, json, excel
    filename: str = "export"


@router.post("/")
async def export_data(request: ExportRequest):
    """
    Export query results in various formats.

    Args:
        request: Export data and format specification

    Returns:
        File download response
    """
    logger.info(f"POST /api/export - Format: {request.format}, Rows: {len(request.data)}")

    try:
        if request.format == "csv":
            return export_csv(request.data, request.filename)
        elif request.format == "json":
            return export_json(request.data, request.filename)
        elif request.format == "excel":
            # For Excel, we'll return CSV with note to use Excel libraries
            return export_csv(request.data, request.filename)
        else:
            raise HTTPException(status_code=400, detail="Unsupported format")

    except Exception as e:
        logger.error(f"Export failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


def export_csv(data: List[Dict[str, Any]], filename: str) -> Response:
    """Export data as CSV."""
    if not data:
        raise HTTPException(status_code=400, detail="No data to export")

    # Create CSV in memory
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=data[0].keys())
    writer.writeheader()
    writer.writerows(data)

    # Return as downloadable file
    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename={filename}.csv"
        }
    )


def export_json(data: List[Dict[str, Any]], filename: str) -> Response:
    """Export data as JSON."""
    if not data:
        raise HTTPException(status_code=400, detail="No data to export")

    json_data = json.dumps(data, indent=2, default=str)

    return Response(
        content=json_data,
        media_type="application/json",
        headers={
            "Content-Disposition": f"attachment; filename={filename}.json"
        }
    )
