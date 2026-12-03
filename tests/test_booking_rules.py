
from datetime import date

from server.booking_service import BookingService


# Use a fixed reference date for repeatable automated tests.
service = BookingService(today=date(2026, 12, 12))


# Test 1: Display all meeting rooms
print("\n========== TEST 1: ROOM LIST ==========")

result = service.list_rooms()

for room in result["rooms"]:
    print(
        room["room_name"],
        "| Capacity:", room["capacity"],
        "| Facilities:", room["facilities"]
    )


# Test 2: Check availability during an existing booking
print("\n========== TEST 2: OVERLAPPING BOOKING ==========")

result = service.search_available_rooms(
    booking_date="2027-01-11",
    start_time="10:30",
    end_time="11:30",
    attendees=3
)

print("Available rooms:")

for room in result.get("available_rooms", []):
    print(room["room_name"])


# Test 3: Check back-to-back booking availability
print("\n========== TEST 3: BACK-TO-BACK BOOKING ==========")

result = service.search_available_rooms(
    booking_date="2027-01-11",
    start_time="11:00",
    end_time="12:00",
    attendees=3
)

print("Available rooms:")

for room in result.get("available_rooms", []):
    print(room["room_name"])
