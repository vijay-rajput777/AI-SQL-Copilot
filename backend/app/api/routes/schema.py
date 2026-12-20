from fastapi import APIRouter, Query

from app.api.deps import SchemaServiceDep
from app.models.schemas import SampleResult, TableDetail, TableSummary

router = APIRouter(prefix="/schema", tags=["schema"])


@router.get("/tables", response_model=list[TableSummary])
def list_tables(svc: SchemaServiceDep) -> list[TableSummary]:
    return svc.tables()


@router.get("/tables/{name}", response_model=TableDetail)
def get_table(name: str, svc: SchemaServiceDep) -> TableDetail:
    return svc.table(name)


@router.get("/tables/{name}/sample", response_model=SampleResult)
def sample_table(
    name: str, svc: SchemaServiceDep, limit: int = Query(20, ge=1, le=100)
) -> SampleResult:
    return svc.sample(name, limit)
