
from copy import deepcopy
from datetime import date

from server.booking_service import BookingService


TEST_DATE = date(2026, 12, 12)


def create_test_service():
    """Create an isolated service without modifying real booking data."""
    service = BookingService(today=TEST_DATE)

    baseline_bookings = [
        deepcopy(booking)
        for booking in service.bookings
        if booking.get("employee_id") == "E999"
    ]

    service.bookings = baseline_bookings
    service._save_bookings = lambda: None

    return service


passed = 0
failed = 0


def report_test(name, success):
    global passed, failed

    if success:
        passed += 1
        print("PASSED")
    else:
        failed += 1
        print("FAILED:", name)


# ==================================================
# SCENARIO 1: ROOMS FOR 6 PEOPLE WITH VIDEO CALL
# ==================================================

print("\n========== SCENARIO 1: ROOMS FOR 6 PEOPLE WITH VIDEO CALL ==========")

service = create_test_service()

result = service.search_available_rooms(
    booking_date="2027-01-11",
    start_time="09:00",
    end_time="10:00",
    attendees=6,
    required_facilities=["video_call"]
)

available_rooms = [
    room["room_name"]
    for room in result.get("available_rooms", [])
]

print("Available rooms:", available_rooms)

expected_rooms = {"Everest", "Nilgiri", "Kodaikanal"}

report_test(
    "Scenario 1",
    not result.get("isError", False)
    and set(available_rooms) == expected_rooms
)


# ==================================================
# SCENARIO 2: BOOK EVEREST
# ==================================================

print("\n========== SCENARIO 2: BOOK EVEREST ==========")

service = create_test_service()

result = service.book_room(
    employee_id="E101",
    room_name="Everest",
    booking_date="2027-01-11",
    start_time="10:00",
    end_time="11:00",
    purpose="Design review",
    attendees=3
)

if result.get("success") and isinstance(result.get("booking"), dict):
    booking = result["booking"]

    print("Booking created:", booking)

    report_test(
        "Scenario 2",
        booking.get("status") == "confirmed"
        and booking.get("employee_id") == "E101"
        and booking.get("room_id") == "R001"
        and booking.get("purpose") == "Design review"
    )
else:
    print("Booking rejected:", result)
    report_test("Scenario 2", False)


# ==================================================
# SCENARIO 3: NILGIRI UNAVAILABLE
# ==================================================

print("\n========== SCENARIO 3: NILGIRI UNAVAILABLE ==========")

service = create_test_service()

result = service.book_room(
    employee_id="E103",
    room_name="Nilgiri",
    booking_date="2027-01-11",
    start_time="10:30",
    end_time="11:30",
    purpose="Team planning",
    attendees=6
)

if result.get("isError"):
    print("Nilgiri correctly rejected.")

    alternatives = result.get("available_alternatives", [])

    alternative_names = [
        room["room_name"]
        for room in alternatives
    ]

    print("Alternative rooms:", alternative_names)

    report_test(
        "Scenario 3",
        "Nilgiri" not in alternative_names
        and len(alternative_names) > 0
    )
else:
    print("Unexpected booking:", result)
    report_test("Scenario 3", False)


# ==================================================
# SCENARIO 4: MISSING MEETING PURPOSE
# ==================================================

print("\n========== SCENARIO 4: MISSING MEETING PURPOSE ==========")

service = create_test_service()

result = service.book_room(
    employee_id="E104",
    room_name="Everest",
    booking_date="2027-01-11",
    start_time="13:00",
    end_time="14:00",
    purpose="",
    attendees=3
)

if result.get("isError"):
    print("Booking correctly rejected.")
    print("Reason:", result.get("message"))
    print("Next action:", result.get("next_action"))

    report_test(
        "Scenario 4",
        "purpose" in result.get("message", "").lower()
    )
else:
    print("Unexpected booking:", result)
    report_test("Scenario 4", False)


# ==================================================
# EXTRA TEST: GENERIC PURPOSE REJECTED
# ==================================================

print("\n========== EXTRA TEST: GENERIC PURPOSE REJECTED ==========")

service = create_test_service()

result = service.book_room(
    employee_id="E105",
    room_name="Everest",
    booking_date="2027-01-11",
    start_time="14:00",
    end_time="15:00",
    purpose="Meeting",
    attendees=3
)

if result.get("isError"):
    print("Generic purpose correctly rejected.")
    report_test("Generic purpose", True)
else:
    print("Unexpected booking:", result)
    report_test("Generic purpose", False)


# ==================================================
# FINAL TEST SUMMARY
# ==================================================

print("\n======================================")
print("SCENARIO TEST SUMMARY")
print("======================================")
print("Total tests:", passed + failed)
print("Passed:", passed)
print("Failed:", failed)

if failed == 0:
    print("\nALL SCENARIO TESTS PASSED!")
else:
    print("\nSOME SCENARIO TESTS FAILED!")
