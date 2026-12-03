
from mcp.server.fastmcp import FastMCP

from server.booking_service import BookingService


# Create the MCP server
mcp = FastMCP("Meeting Room Booking Assistant")

# Create the booking service
booking_service = BookingService()


@mcp.tool()
def list_rooms() -> dict:
    """List all meeting rooms with their capacity and facilities."""
    return booking_service.list_rooms()


@mcp.tool()
def search_available_rooms(
    booking_date: str,
    start_time: str,
    end_time: str,
    attendees: int,
    required_facilities: list[str] | None = None
) -> dict:
    """
    Find available rooms for a date, time, attendee count,
    and optional required facilities.

    Date format: YYYY-MM-DD
    Time format: HH:MM (24-hour format)
    """
    return booking_service.search_available_rooms(
        booking_date=booking_date,
        start_time=start_time,
        end_time=end_time,
        attendees=attendees,
        required_facilities=required_facilities
    )


@mcp.tool()
def book_room(
    employee_id: str,
    room_name: str,
    booking_date: str,
    start_time: str,
    end_time: str,
    purpose: str,
    attendees: int
) -> dict:
    """
    Book a meeting room.

    The booking service validates availability and all booking rules
    before confirming the booking.
    """
    return booking_service.book_room(
        employee_id=employee_id,
        room_name=room_name,
        booking_date=booking_date,
        start_time=start_time,
        end_time=end_time,
        purpose=purpose,
        attendees=attendees
    )


@mcp.tool()
def cancel_booking(
    employee_id: str,
    booking_id: str
) -> dict:
    """Cancel a booking. Only the booking owner can cancel it."""
    return booking_service.cancel_booking(
        employee_id=employee_id,
        booking_id=booking_id
    )


if __name__ == "__main__":
    mcp.run(transport="stdio")
