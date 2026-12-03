
# Meeting Room Booking Assistant - Architecture

## 1. Overview

The Meeting Room Booking Assistant uses a modular architecture with three main components:

- AI Agent
- MCP Client
- MCP Server

The AI Agent understands employee requests and selects the appropriate MCP tools. The MCP Client communicates with the MCP Server using the stdio transport. The MCP Server executes room and booking operations through the Booking Service.

## 2. Architecture Diagram

```mermaid
flowchart TD
    U["Employee"]
    A["Gemini AI Agent"]
    P["System Prompt and Agent Logic"]
    C["MCP Client"]
    T["MCP Tool Discovery and Execution"]
    S["MCP Server - stdio"]
    B["Booking Service"]
    R[("rooms.json")]
    D[("bookings.json")]

    U --> A
    A <--> P
    A <--> C
    C <--> T
    T <--> S
    S --> B
    B <--> R
    B <--> D
```

## 3. Component Responsibilities

### AI Agent

File: `agent/agent.py`

Responsibilities:

- Receives natural-language employee requests.
- Uses Google Gemini to understand requests.
- Follows the Think → Act → Observe workflow.
- Selects MCP tools based on the employee's request.
- Maintains conversation history.
- Handles temporary Gemini generation errors.
- Checks booking requirements before allowing booking operations.

### Agent Prompts

File: `agent/prompts.py`

Responsibilities:

- Defines assistant behavior.
- Provides booking and cancellation instructions.
- Defines required booking information.
- Guides the agent to check availability before booking.

### MCP Client

File: `client/mcp_client.py`

Responsibilities:

- Starts the MCP server process.
- Establishes an MCP connection using stdio.
- Discovers available MCP tools.
- Sends tool execution requests.
- Returns tool results to the AI Agent.
- Closes the connection cleanly.

### MCP Server

File: `server/server.py`

Responsibilities:

- Exposes room and booking operations as MCP tools.
- Receives requests from the MCP Client.
- Passes requests to the Booking Service.
- Returns operation results and validation errors.

### Booking Service

File: `server/booking_service.py`

Responsibilities:

- Loads room and booking information.
- Checks room availability.
- Validates booking dates and times.
- Checks room capacity.
- Prevents overlapping bookings.
- Creates confirmed bookings.
- Validates booking cancellation ownership.
- Saves booking changes.

### JSON Storage

Files:

- `server/data/rooms.json`
- `server/data/bookings.json`

Responsibilities:

- `rooms.json` stores room IDs, names, capacities, and facilities.
- `bookings.json` stores booking IDs, employee IDs, room IDs, dates, times, purposes, attendees, and booking statuses.

## 4. MCP Tools

| MCP Tool | Responsibility |
|---|---|
| `list_rooms` | Lists meeting rooms and facilities. |
| `search_available_rooms` | Searches rooms matching booking requirements. |
| `book_room` | Validates and creates a room booking. |
| `cancel_booking` | Validates ownership and cancels a booking. |

## 5. Booking Workflow

```mermaid
flowchart TD
    A["Employee submits booking request"]
    B["Gemini Agent understands request"]
    C{"All required details available?"}
    D["Ask employee for missing details"]
    E["Call search_available_rooms"]
    F{"Requested room available?"}
    G["Suggest alternative rooms"]
    H["Call book_room"]
    I{"Server validation successful?"}
    J["Explain rejection and next action"]
    K["Return booking confirmation"]

    A --> B
    B --> C
    C -- No --> D
    D --> A
    C -- Yes --> E
    E --> F
    F -- No --> G
    G --> A
    F -- Yes --> H
    H --> I
    I -- No --> J
    I -- Yes --> K
```

## 6. Booking Validation Rules

The Booking Service enforces:

1. Monday to Friday booking.
2. Working hours from 09:00 to 19:00.
3. Booking start and end times must follow 30-minute increments.
4. Minimum duration of 30 minutes.
5. Maximum duration of 3 hours.
6. No overlapping bookings in the same room.
7. Back-to-back bookings are allowed.
8. Attendee count must not exceed room capacity.
9. Bookings must be in the future and within 30 days.
10. Only the booking owner can cancel a booking.
11. A specific meeting purpose is required.

## 7. Technology Stack

- Python
- Google Gemini
- Google GenAI SDK
- Model Context Protocol (MCP)
- MCP stdio transport
- JSON file storage
- python-dotenv

## 8. Execution Flow

1. The employee starts the application through `main.py`.
2. The MCP Client connects to the MCP Server.
3. The AI Agent discovers the available MCP tools.
4. The employee submits a natural-language request.
5. Gemini determines which MCP tool is required.
6. The MCP Client sends the tool request to the MCP Server.
7. The Booking Service validates and executes the operation.
8. The MCP Server returns the result.
9. The AI Agent observes the result and responds to the employee.
10. The application closes the MCP connection when the employee exits.
