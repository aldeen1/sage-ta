from fastapi import APIRouter, Depends, Response

from ...core.dependencies import get_template_service
from ...services.template_service import TemplateService

router = APIRouter(tags=["template"])

XLSX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


@router.get("/template.xlsx")
def download_template(service: TemplateService = Depends(get_template_service)) -> Response:
    return Response(
        content=service.build_template(),
        media_type=XLSX_MEDIA_TYPE,
        headers={"Content-Disposition": 'attachment; filename="templat_sage_risk.xlsx"'},
    )
