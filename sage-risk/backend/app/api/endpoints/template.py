from fastapi import APIRouter, Depends, Response

from ...core.dependencies import get_template_service
from ...services.template_service import TemplateService

router = APIRouter(tags=["template"])

XLSX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _xlsx_download(content: bytes, filename: str) -> Response:
    headers = {"Content-Disposition": f'attachment; filename="{filename}"'}
    return Response(content=content, media_type=XLSX_MEDIA_TYPE, headers=headers)


@router.get("/template.xlsx")
def download_template(service: TemplateService = Depends(get_template_service)) -> Response:
    return _xlsx_download(service.build_template(), "templat_sage_risk.xlsx")


@router.get("/sample.xlsx")
def download_sample(service: TemplateService = Depends(get_template_service)) -> Response:
    return _xlsx_download(service.build_sample(), "data_sampel_sage_risk.xlsx")
