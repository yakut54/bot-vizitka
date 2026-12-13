from app.db.business import BUSINESS_FIELDS, BusinessMixin
from app.db.connection import ConnectionMixin
from app.db.leads import LeadsMixin, StatesMixin
from app.db.maintenance import MaintenanceMixin
from app.db.schema import INSERT_SQL, SCHEMA_STATEMENTS
from app.db.updates import UpdatesMixin


class Database(
    ConnectionMixin,
    BusinessMixin,
    LeadsMixin,
    StatesMixin,
    UpdatesMixin,
    MaintenanceMixin,
):
    pass


__all__ = [
    "BUSINESS_FIELDS",
    "Database",
    "INSERT_SQL",
    "SCHEMA_STATEMENTS",
]
