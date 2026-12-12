"""Isolated unit tests for citizen report services."""

import unittest
from unittest.mock import MagicMock, patch

from fastapi import Request
from sqlalchemy.exc import SQLAlchemyError

from backend.app.models.audit_log import AuditLog
from backend.app.models.operational_report import OperationalReport
from backend.app.schemas.operational_report import OperationalReportCreate
from backend.app.services.citizen_report_service import (
    submit_citizen_report,
    list_own_citizen_reports,
)


def make_request():
    return Request({
        "type": "http",
        "http_version": "1.1",
        "method": "POST",
        "scheme": "http",
        "path": "/reports/citizen",
        "raw_path": b"/reports/citizen",
        "query_string": b"",
        "headers": [],
        "client": ("127.0.0.1", 12345),
        "server": ("testserver", 80),
    })


class TestCitizenReportService(unittest.TestCase):

    def setUp(self):
        self.db = MagicMock()
        self.report_data = OperationalReportCreate(
            report_title="Test citizen report",
            description="Synthetic report for service testing.",
            incident_location="Maseru",
        )

    @patch(
        "backend.app.services.citizen_report_service.generate_report_reference",
        return_value="IPOS-TEST-CITIZEN-001",
    )
    def test_submission_creates_citizen_report_and_audit(
        self,
        reference_generator,
    ):
        def assign_report_id():
            for item in self.db.add.call_args_list:
                report = item.args[0]
                if isinstance(report, OperationalReport):
                    report.report_id = 501

        self.db.flush.side_effect = assign_report_id

        def refresh_report(report):
            report.created_at = None
            report.updated_at = None

        self.db.refresh.side_effect = refresh_report

        report = submit_citizen_report(
            db=self.db,
            report_data=self.report_data,
            submitted_by_account_id=25,
            request=make_request(),
        )

        self.assertIsInstance(report, OperationalReport)
        self.assertEqual(report.source_type, "CITIZEN")
        self.assertEqual(report.submitted_by_account_id, 25)
        self.assertEqual(report.status, "PENDING_TRIAGE")
        self.assertIsNone(report.station_id)
        self.assertEqual(
            report.report_reference,
            "IPOS-TEST-CITIZEN-001",
        )

        added_objects = [
            call.args[0]
            for call in self.db.add.call_args_list
        ]

        audit_events = [
            item for item in added_objects
            if isinstance(item, AuditLog)
        ]

        self.assertEqual(len(audit_events), 1)

        audit = audit_events[0]
        self.assertEqual(audit.actor_id, 25)
        self.assertEqual(audit.action, "CIVILIAN_REPORT_SUBMITTED")
        self.assertEqual(audit.entity_type, "OPERATIONAL_REPORT")
        self.assertEqual(audit.entity_id, "501")
        self.assertEqual(audit.details["source_type"], "CITIZEN")

        self.db.flush.assert_called_once()
        self.db.commit.assert_called_once()
        self.db.refresh.assert_called_once_with(report)
        self.db.rollback.assert_not_called()

    def test_audit_failure_rolls_back_submission(self):
        self.db.flush.side_effect = SQLAlchemyError(
            "Simulated database failure"
        )

        from fastapi import HTTPException

        with self.assertRaises(HTTPException) as context:
            submit_citizen_report(
                db=self.db,
                report_data=self.report_data,
                submitted_by_account_id=25,
                request=make_request(),
            )

        self.assertEqual(context.exception.status_code, 500)
        self.db.rollback.assert_called_once()
        self.db.commit.assert_not_called()

    def test_own_reports_query_filters_account_and_source(self):
        query = self.db.query.return_value
        filtered_query = query.filter.return_value
        ordered_query = filtered_query.order_by.return_value
        ordered_query.all.return_value = []

        result = list_own_citizen_reports(
            db=self.db,
            citizen_account_id=25,
        )

        self.assertEqual(result, [])
        self.db.query.assert_called_once_with(OperationalReport)
        query.filter.assert_called_once()
        filtered_query.order_by.assert_called_once()
        ordered_query.all.assert_called_once()


if __name__ == "__main__":
    unittest.main(verbosity=2)
