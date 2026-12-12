"""Register IPOS ORM models and their foreign-key targets."""

from backend.app.models.person import Person
from backend.app.models.role import Role
from backend.app.models.station import Station
from backend.app.models.account import Account
from backend.app.models.officer import Officer

from backend.app.models.operational_report import OperationalReport
from backend.app.models.audit_log import AuditLog
from backend.app.models.report_station_assignment import ReportStationAssignment
from backend.app.models.report_access import ReportAccess

__all__ = [
    "Person",
    "Role",
    "Station",
    "Account",
    "Officer",
    "OperationalReport",
    "AuditLog",
    "ReportStationAssignment",
    "ReportAccess",
]
