
import json
from datetime import date, datetime, time, timedelta
from pathlib import Path
from uuid import uuid4


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "server" / "data"

ROOMS_FILE = DATA_DIR / "rooms.json"
BOOKINGS_FILE = DATA_DIR / "bookings.json"


class BookingService:

    def __init__(self, today=None):
      self.today = today if today is not None else date.today()
      self.rooms = self._load_json(ROOMS_FILE)
      self.bookings = self._load_json(BOOKINGS_FILE) if BOOKINGS_FILE.exists() else []

    # -----------------------------------------
    # JSON FILE OPERATIONS
    # -----------------------------------------

    def _load_json(self, file_path):
        with open(file_path, "r", encoding="utf-8") as file:
            return json.load(file)

    def _save_bookings(self):
        with open(BOOKINGS_FILE, "w", encoding="utf-8") as file:
            json.dump(self.bookings, file, indent=4)

    # -----------------------------------------
    # ERROR RESPONSE
    # -----------------------------------------

    def _error(self, message, next_action, **extra):
        response = {
            "isError": True,
            "message": message,
            "next_action": next_action
        }
        response.update(extra)
        return response

    # -----------------------------------------
    # FIND ROOM
    # -----------------------------------------

    def _get_room(self, room_name):
        if not isinstance(room_name, str):
            return None

        for room in self.rooms:
            if room["room_name"].strip().lower() == room_name.strip().lower():
                return room

        return None

    # -----------------------------------------
    # VALIDATE DATE AND TIME
    # -----------------------------------------

    def _validate_date_and_time(
        self,
        booking_date,
        start_time,
        end_time
    ):
        try:
            selected_date = date.fromisoformat(booking_date)
        except (ValueError, TypeError):
            return self._error(
                "Invalid booking date.",
                "Provide the date in YYYY-MM-DD format."
            )

        try:
            start = datetime.strptime(start_time, "%H:%M").time()
            end = datetime.strptime(end_time, "%H:%M").time()
        except (ValueError, TypeError):
            return self._error(
                "Invalid booking time.",
                "Provide start and end times in HH:MM format."
            )

        # Booking must be in the future.
        if selected_date <= self.today:
            return self._error(
                "Bookings must be made for a future date.",
                "Choose a future date."
            )

        # Maximum booking window: 30 days.
        if selected_date > self.today + timedelta(days=30):
            return self._error(
                "Bookings can only be made up to 30 days in advance.",
                "Choose a date within the next 30 days."
            )

        # Monday = 0, Sunday = 6.
        if selected_date.weekday() >= 5:
            return self._error(
                "Meeting rooms can only be booked Monday to Friday.",
                "Choose a weekday."
            )

        # Only 30-minute increments are allowed.
        if start.minute not in (0, 30) or end.minute not in (0, 30):
            return self._error(
                "Bookings must start and end in 30-minute increments.",
                "Choose times ending in :00 or :30."
            )

        start_datetime = datetime.combine(selected_date, start)
        end_datetime = datetime.combine(selected_date, end)

        duration = (end_datetime - start_datetime).total_seconds() / 60

        if duration <= 0:
            return self._error(
                "End time must be later than start time.",
                "Provide a valid start and end time."
            )

        if duration < 30 or duration > 180:
            return self._error(
                "Booking duration must be between 30 minutes and 3 hours.",
                "Choose a duration between 30 minutes and 3 hours."
            )

        opening_time = time(9, 0)
        closing_time = time(19, 0)

        if start < opening_time or end > closing_time:
            return self._error(
                "Meeting rooms are available only between 09:00 and 19:00.",
                "Choose a time within working hours."
            )

        return None

    # -----------------------------------------
    # LIST ALL ROOMS
    # -----------------------------------------

    def list_rooms(self):
        return {
            "rooms": self.rooms,
            "count": len(self.rooms)
        }

    # -----------------------------------------
    # SEARCH AVAILABLE ROOMS
    # -----------------------------------------

    def search_available_rooms(
        self,
        booking_date,
        start_time,
        end_time,
        attendees,
        required_facilities=None
    ):

        if (
            not isinstance(attendees, int)
            or isinstance(attendees, bool)
            or attendees <= 0
        ):
            return self._error(
                "Invalid attendee count.",
                "Provide a positive whole number of attendees."
            )

        if required_facilities is None:
            required_facilities = []

        if not isinstance(required_facilities, list):
            return self._error(
                "Invalid facilities selection.",
                "Provide required facilities as a list."
            )

        validation_error = self._validate_date_and_time(
            booking_date,
            start_time,
            end_time
        )

        if validation_error:
            return validation_error

        available_rooms = []

        requested_start = datetime.combine(
            date.fromisoformat(booking_date),
            datetime.strptime(start_time, "%H:%M").time()
        )

        requested_end = datetime.combine(
            date.fromisoformat(booking_date),
            datetime.strptime(end_time, "%H:%M").time()
        )

        for room in self.rooms:

            # Check room capacity.
            if room["capacity"] < attendees:
                continue

            # Check required facilities.
            room_facilities = [
                facility.lower()
                for facility in room.get("facilities", [])
            ]

            if not all(
                facility.lower() in room_facilities
                for facility in required_facilities
            ):
                continue

            # Check existing bookings.
            is_booked = False

            for booking in self.bookings:

                if booking["room_id"] != room["room_id"]:
                    continue

                if booking["date"] != booking_date:
                    continue

                if booking.get("status") != "confirmed":
                    continue

                existing_start = datetime.combine(
                    date.fromisoformat(booking["date"]),
                    datetime.strptime(
                        booking["start_time"], "%H:%M"
                    ).time()
                )

                existing_end = datetime.combine(
                    date.fromisoformat(booking["date"]),
                    datetime.strptime(
                        booking["end_time"], "%H:%M"
                    ).time()
                )

                # Overlapping bookings are not allowed.
                # Back-to-back bookings are allowed.
                if (
                    existing_start < requested_end
                    and requested_start < existing_end
                ):
                    is_booked = True
                    break

            if not is_booked:
                available_rooms.append(room)

        return {
            "available_rooms": available_rooms,
            "count": len(available_rooms),
            "message": (
                "Available rooms found."
                if available_rooms
                else "No rooms are available for the requested details."
            )
        }

    # -----------------------------------------
    # BOOK A ROOM
    # -----------------------------------------

    def book_room(
        self,
        employee_id,
        room_name,
        booking_date,
        start_time,
        end_time,
        purpose,
        attendees
    ):

        # Validate employee ID.
        if not isinstance(employee_id, str) or not employee_id.strip():
            return self._error(
                "Employee ID is required.",
                "Ask the employee to provide their employee ID."
            )

        # Validate meeting purpose.
        if not isinstance(purpose, str) or not purpose.strip():
            return self._error(
                "Booking purpose is required.",
                "Ask the employee to provide a meeting purpose."
            )

        generic_purposes = {
            "meeting",
            "discussion",
            "general",
            "meeting room",
            "general meeting"
        }

        normalized_purpose = " ".join(purpose.strip().lower().split())

        if normalized_purpose in generic_purposes:
            return self._error(
                "A specific meeting purpose is required.",
                "Ask the employee what the meeting is about. "
                "Do not use a generic default purpose."
            )

        # Validate attendee count.
        if (
            not isinstance(attendees, int)
            or isinstance(attendees, bool)
            or attendees <= 0
        ):
            return self._error(
                "Invalid attendee count.",
                "Provide a positive whole number of attendees."
            )

        # Validate room name.
        room = self._get_room(room_name)

        if room is None:
            return self._error(
                f"Room '{room_name}' does not exist.",
                "Use list_rooms to check the available room names."
            )

        # Check room capacity.
        if attendees > room["capacity"]:
            return self._error(
                f"{room_name} can accommodate only "
                f"{room['capacity']} people.",
                "Choose a room with sufficient capacity."
            )

        # Always check availability before booking.
        availability = self.search_available_rooms(
            booking_date=booking_date,
            start_time=start_time,
            end_time=end_time,
            attendees=attendees
        )

        if availability.get("isError"):
            return availability

        available_rooms = availability["available_rooms"]

        requested_room_available = any(
            available_room["room_id"] == room["room_id"]
            for available_room in available_rooms
        )

        if not requested_room_available:
            alternatives = [
                available_room
                for available_room in available_rooms
                if available_room["room_id"] != room["room_id"]
            ]

            return self._error(
                f"{room_name} is not available for the requested date and time.",
                "Choose one of the available alternative rooms.",
                available_alternatives=alternatives
            )

        # Create booking.
        booking = {
            "booking_id": f"BK{uuid4().hex[:8].upper()}",
            "room_id": room["room_id"],
            "employee_id": employee_id.strip(),
            "date": booking_date,
            "start_time": start_time,
            "end_time": end_time,
            "purpose": purpose.strip(),
            "attendees": attendees,
            "status": "confirmed"
        }

        self.bookings.append(booking)
        self._save_bookings()

        return {
            "success": True,
            "message": "Meeting room booked successfully.",
            "booking": booking
        }

    # -----------------------------------------
    # CANCEL A BOOKING
    # -----------------------------------------

    def cancel_booking(self, employee_id, booking_id):

        if not isinstance(employee_id, str) or not employee_id.strip():
            return self._error(
                "Employee ID is required.",
                "Provide the employee ID associated with the booking."
            )

        if not isinstance(booking_id, str) or not booking_id.strip():
            return self._error(
                "Booking ID is required.",
                "Provide a valid booking ID."
            )

        booking = next(
            (
                item for item in self.bookings
                if item["booking_id"].lower() == booking_id.strip().lower()
            ),
            None
        )

        if booking is None:
            return self._error(
                "Booking not found.",
                "Check the booking ID and try again."
            )

        if booking.get("status") != "confirmed":
            return self._error(
                "This booking is not currently confirmed.",
                "Check the booking status."
            )

        # Only the booking owner can cancel.
        if booking["employee_id"].lower() != employee_id.strip().lower():
            return self._error(
                "You are not authorized to cancel this booking.",
                "Only the employee who created the booking can cancel it."
            )

        booking["status"] = "cancelled"
        self._save_bookings()

        return {
            "success": True,
            "message": "Booking cancelled successfully.",
            "booking": booking
        }
