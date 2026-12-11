from asyncio import to_thread
from typing import Annotated

from fastapi import APIRouter, Path, Query, Response

from todo_api.enums.list_export_format import ListExportFormat
from todo_api.schemas.lists.list_export_query import ListExportQuery
from todo_api.services.lists.exports.generate_list_csv import (
    generate_list_csv,
)
from todo_api.services.lists.exports.generate_list_pdf import (
    generate_list_pdf,
)
from todo_api.services.lists.exports.get_list_export_data import (
    get_list_export_data,
)

from .dependencies import CurrentUser, DatabaseSession


router = APIRouter()


@router.get(
    "/{list_id}/export",
    response_class=Response,
    response_model=None,
    responses={
        200: {
            "description": "Download the list as CSV or PDF.",
            "content": {
                "text/csv": {
                    "schema": {
                        "type": "string",
                        "format": "binary",
                    },
                },
                "application/pdf": {
                    "schema": {
                        "type": "string",
                        "format": "binary",
                    },
                },
            },
        },
    },
)
async def export_list(
    list_id: Annotated[int, Path(gt=0)],
    options: Annotated[ListExportQuery, Query()],
    database: DatabaseSession,
    current_user: CurrentUser,
) -> Response:
    data = await get_list_export_data(
        database=database,
        list_id=list_id,
        current_user=current_user,
        options=options,
    )

    if options.format == ListExportFormat.CSV:
        content = await to_thread(generate_list_csv, data)
        media_type = "text/csv"
        extension = "csv"
    else:
        content = await to_thread(generate_list_pdf, data)
        media_type = "application/pdf"
        extension = "pdf"

    filename = f"list-{data.list_id}.{extension}"

    return Response(
        content=content,
        media_type=media_type,
        headers={
            "Content-Disposition": (
                f'attachment; filename="{filename}"'
            ),
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )