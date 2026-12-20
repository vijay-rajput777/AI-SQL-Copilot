import pytest
from sqlalchemy import Engine

from app.core.errors import NotFoundError
from app.services.schema_service import SchemaService

pytestmark = pytest.mark.integration


def test_lists_tables_and_details(readonly_engine: Engine) -> None:
    svc = SchemaService(readonly_engine)
    names = [t.name for t in svc.tables()]
    assert names and names == sorted(names)
    detail = svc.table(names[0])
    assert detail.columns


def test_sample_is_bounded_and_whitelisted(readonly_engine: Engine) -> None:
    svc = SchemaService(readonly_engine)
    name = svc.tables()[0].name
    assert svc.sample(name, 5).row_count <= 5
    with pytest.raises(NotFoundError):
        svc.sample("users; DROP TABLE x", 5)
