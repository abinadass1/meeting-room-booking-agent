
import json
import tempfile
from datetime import date
from pathlib import Path
from unittest.mock import patch

from server.booking_service import BookingService


def run_tests():

    print("\n========== CANCELLATION TESTS ==========")

    # Create temporary booking storage.
    # The actual bookings.json will NOT be modified.
    with tempfile.TemporaryDirectory() as temp_dir:

        test_file = Path(temp_dir) / "test_bookings.json"

        test_bookings = [
            {
                "booking_id": "BKTESTOWNER001",
                "room_id": "R001",
                "employee_id": "E101",
                "date": "2026-12-18",
                "start_time": "10:00",
                "end_time": "11:00",
                "purpose": "Project review",
                "attendees": 3,
                "status": "confirmed"
            },
            {
                "booking_id": "BKTESTOTHER001",
                "room_id": "R002",
                "employee_id": "E102",
                "date": "2026-12-18",
                "start_time": "11:00",
                "end_time": "12:00",
                "purpose": "Team meeting",
                "attendees": 4,
                "status": "confirmed"
            }
        ]

        test_file.write_text(
            json.dumps(test_bookings, indent=4),
            encoding="utf-8"
        )

        with patch(
            "server.booking_service.BOOKINGS_FILE",
            test_file
        ):

            service = BookingService(today=date(2026, 12, 4))

            # TEST 1: Booking owner can cancel.
            result = service.cancel_booking(
                "E101",
                "BKTESTOWNER001"
            )

            assert result.get("success") is True
            assert result["booking"]["status"] == "cancelled"

            print("TEST 1: Booking owner cancellation - PASSED")

            # TEST 2: Another employee cannot cancel.
            result = service.cancel_booking(
                "E999",
                "BKTESTOTHER001"
            )

            assert result.get("isError") is True
            assert "not authorized" in result["message"].lower()

            print("TEST 2: Unauthorized cancellation - PASSED")

            # TEST 3: Invalid booking ID is rejected.
            result = service.cancel_booking(
                "E101",
                "BKINVALID999"
            )

            assert result.get("isError") is True
            assert "not found" in result["message"].lower()

            print("TEST 3: Invalid booking ID - PASSED")

            # TEST 4: Already cancelled booking cannot be cancelled again.
            result = service.cancel_booking(
                "E101",
                "BKTESTOWNER001"
            )

            assert result.get("isError") is True

            print("TEST 4: Already cancelled booking - PASSED")

            # Confirm test data was saved only in temporary storage.
            saved_bookings = json.loads(
                test_file.read_text(encoding="utf-8")
            )

            assert saved_bookings[0]["status"] == "cancelled"
            assert saved_bookings[1]["status"] == "confirmed"

            print("TEST 5: Temporary storage verification - PASSED")

    print("\n======================================")
    print("CANCELLATION TEST SUMMARY")
    print("======================================")
    print("Total tests: 5")
    print("Passed: 5")
    print("Failed: 0")
    print("\nALL CANCELLATION TESTS PASSED!")


if __name__ == "__main__":
    run_tests()
