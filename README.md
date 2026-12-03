# Meeting Room Booking Assistant with MCP

An AI-powered Meeting Room Booking Assistant built using Python, the Model Context Protocol (MCP), and Google Gemini.

The assistant helps employees list meeting rooms, check room availability, book meeting rooms, and cancel existing bookings through natural-language conversations.

## Features

- **Room listing:** Retrieve meeting rooms, capacities, and available facilities.
- **Availability checking:** Find rooms based on date, time, attendee count, and required facilities.
- **Room booking:** Book an available room after validating the required information.
- **Booking cancellation:** Cancel a booking after verifying the employee's ownership.
- **AI agent:** Uses a Think → Act → Observe workflow.
- **MCP integration:** The agent accesses room and booking operations through MCP tools.
- **Booking validation:** Enforces booking rules on the MCP server.
- **Error handling:** Returns understandable validation errors and next actions.
- **Duplicate protection:** Checks availability before allowing a booking through the agent.

## Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python |
| AI model | Google Gemini |
| Agent framework | Google GenAI SDK |
| Tool integration | Model Context Protocol (MCP) |
| Server transport | MCP stdio |
| Environment configuration | python-dotenv |
| Booking storage | JSON files |

## Project Structure

```text
meeting-room-booking-agent/
│
├── agent/
│   ├── __init__.py
│   ├── agent.py
│   └── prompts.py
│
├── client/
│   ├── __init__.py
│   └── mcp_client.py
│
├── server/
│   ├── __init__.py
│   ├── server.py
│   ├── booking_service.py
│   └── data/
│       ├── rooms.json
│       └── bookings.json
│
├── tests/
│   ├── test_booking_rules.py
│   └── test_scenarios.py
│
├── docs/
│   └── architecture.md
│
├── main.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Booking Rules

The MCP server enforces the following booking rules:

1. Meetings can be booked Monday through Friday.
2. Working hours are 09:00 AM to 07:00 PM.
3. Booking times must follow 30-minute increments.
4. Booking duration must be between 30 minutes and 3 hours.
5. A room cannot have overlapping confirmed bookings.
6. Back-to-back bookings are allowed.
7. Attendee count cannot exceed room capacity.
8. Bookings must be in the future and within the next 30 days.
9. Only the employee who created a booking can cancel it.
10. A specific meeting purpose is required.

## MCP Tools

The MCP server exposes four tools:

| Tool | Description |
|---|---|
| `list_rooms` | Lists available meeting rooms and their facilities. |
| `search_available_rooms` | Checks room availability for the requested criteria. |
| `book_room` | Creates a booking after server-side validation. |
| `cancel_booking` | Cancels a booking after ownership validation. |

## Installation and Setup

### 1. Clone the repository

```powershell
git clone YOUR_GITHUB_REPOSITORY_URL
cd meeting-room-booking-agent
```

### 2. Create a virtual environment

```powershell
python -m venv venv
```

### 3. Activate the virtual environment

```powershell
.\venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```powershell
pip install -r requirements.txt
```

### 5. Configure environment variables

Create a `.env` file in the project root.

```env
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-3.1-flash-lite
```

Never commit the `.env` file or expose your API key.

### 6. Run the application

```powershell
python .\main.py
```

The application connects to the MCP server through stdio and starts the interactive assistant.

Type `exit` to close the application.

Type `reset` to clear the conversation history.

## Running Tests

### Booking rule tests

```powershell
python .\tests\test_booking_rules.py
```

### Scenario tests

```powershell
python .\tests\test_scenarios.py
```

The scenario tests cover:

1. Finding rooms for six attendees with video-call facilities.
2. Successfully booking the Everest room.
3. Rejecting an unavailable Nilgiri room and identifying alternatives.
4. Rejecting a booking without a meeting purpose.
5. Rejecting a generic meeting purpose.

## Test Results

The current scenario test run completed successfully:

- Total tests: 5
- Passed: 5
- Failed: 0

The booking rule tests also completed successfully for room listing, overlapping bookings, and back-to-back bookings.

## Architecture

The project separates the AI agent, MCP client, and MCP server.

- **AI Agent:** Understands employee requests and decides which tools to call.
- **MCP Client:** Connects to the MCP server, discovers tools, and executes tool calls.
- **MCP Server:** Owns room and booking operations and enforces booking rules.
- **JSON Storage:** Stores room information and booking records.

See `docs/architecture.md` for the architecture diagram.

## Important Notes

- The MCP server is responsible for enforcing booking rules.
- The AI agent must not directly access or modify booking JSON files.
- The agent uses availability checks before allowing booking operations.
- Test scenarios use a controlled reference date to validate future-booking rules.
- The live application uses the system's current date.
- Gemini API availability can occasionally produce temporary service errors.

## Author

Meeting Room Booking Assistant — Agent with MCP

Developed as part of the Crytonix AI Workshop assignment.
