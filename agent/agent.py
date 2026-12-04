
import json
import os
import time
from datetime import date

from google import genai
from google.genai import types

from agent.prompts import SYSTEM_PROMPT


MAX_STEPS = 8
MAX_GENERATION_RETRIES = 3


class MeetingRoomAgent:

    def __init__(self, mcp_client):

        self.mcp_client = mcp_client

        api_key = os.getenv("GEMINI_API_KEY")

        self.model = os.getenv(
            "GEMINI_MODEL",
            "gemini-3.1-flash-lite"
        )

        if not api_key or api_key == "PASTE_YOUR_GEMINI_KEY_HERE":
            raise ValueError(
                "Gemini API key is missing. "
                "Please configure GEMINI_API_KEY in your .env file."
            )

        self.gemini = genai.Client(api_key=api_key)

        # Maintain conversation history.
        self.contents = []

    # -----------------------------------------
    # CURRENT DATE AND SYSTEM INSTRUCTIONS
    # -----------------------------------------

    def get_system_instruction(self):

        current_date = date.today().isoformat()

        return (
            f"{SYSTEM_PROMPT}\n\n"
            f"CURRENT DATE: {current_date}.\n"
            "This is the authoritative current date.\n"
            "Never invent a different current date.\n"
            "Never convert a requested future date into a past date.\n"
            "Interpret relative dates using this current date.\n"
            "If a date is ambiguous, ask the employee to clarify."
        )

    # -----------------------------------------
    # GEMINI GENERATION WITH SAFE RETRIES
    # -----------------------------------------

    def generate_content_with_retry(self, gemini_tools):

        for attempt in range(MAX_GENERATION_RETRIES + 1):

            try:

                return self.gemini.models.generate_content(
                    model=self.model,
                    contents=self.contents,
                    config=types.GenerateContentConfig(
                        system_instruction=self.get_system_instruction(),
                        tools=gemini_tools,
                        temperature=0
                    )
                )

            except Exception as error:

                error_message = str(error).lower()

                temporary_error = any(
                    keyword in error_message
                    for keyword in [
                        "503",
                        "unavailable",
                        "429",
                        "resource_exhausted",
                        "500",
                        "502",
                        "504",
                        "deadline_exceeded"
                    ]
                )

                if not temporary_error:
                    raise

                if attempt >= MAX_GENERATION_RETRIES:

                    print(
                        "\n[Agent Retry] Maximum Gemini retries reached."
                    )

                    raise

                delay = 2 ** (attempt + 1)

                print(
                    "\n[Agent Retry] Temporary Gemini error."
                    f"\n[Agent Retry] Attempt {attempt + 1}/"
                    f"{MAX_GENERATION_RETRIES}"
                    f"\n[Agent Retry] Waiting {delay} seconds..."
                )

                # Retry Gemini generation only.
                # Never repeat an already completed MCP booking call.
                time.sleep(delay)

    # -----------------------------------------
    # GET MCP TOOLS AND CONVERT TO GEMINI FORMAT
    # -----------------------------------------

    async def get_gemini_tools(self):

        mcp_tools = await self.mcp_client.get_tools()

        declarations = []

        for tool in mcp_tools:

            declarations.append(
                types.FunctionDeclaration(
                    name=tool.name,
                    description=tool.description or "",
                    parameters_json_schema=tool.inputSchema
                )
            )

        return [
            types.Tool(
                function_declarations=declarations
            )
        ]

    # -----------------------------------------
    # EXTRACT MCP TOOL RESULT
    # -----------------------------------------

    def extract_tool_result(self, result):

        content = []

        for item in result.content:

            if hasattr(item, "text"):
                content.append(item.text)

            else:
                content.append(str(item))

        content_text = "\n".join(content)

        # Check MCP protocol-level errors.
        is_error = bool(
            getattr(result, "isError", False)
        )

        # Check application/business-rule errors.
        try:

            response_data = json.loads(content_text)

            if isinstance(response_data, dict):

                if response_data.get("isError") is True:
                    is_error = True

        except (json.JSONDecodeError, TypeError):
            pass

        return {
            "content": content_text,
            "is_error": is_error
        }

    # -----------------------------------------
    # NORMALIZE TEXT
    # -----------------------------------------

    def normalize_text(self, value):

        if not isinstance(value, str):
            return ""

        return " ".join(value.lower().split())

    # -----------------------------------------
    # AVAILABILITY CHECK KEY
    # -----------------------------------------

    def availability_key(self, arguments):

        return (
            str(arguments.get("booking_date", "")),
            str(arguments.get("start_time", "")),
            str(arguments.get("end_time", "")),
            str(arguments.get("attendees", ""))
        )

    # -----------------------------------------
    # BOOKING PURPOSE VALIDATION
    # -----------------------------------------

    def validate_booking_tool_call(
        self,
        arguments,
        user_message
    ):

        purpose = arguments.get("purpose")

        normalized_purpose = self.normalize_text(purpose)

        normalized_message = self.normalize_text(
            user_message
        )

        generic_purposes = {
            "meeting",
            "discussion",
            "general",
            "meeting room",
            "general meeting"
        }

        if not normalized_purpose:

            return {
                "valid": False,
                "message": "A meeting purpose is required.",
                "next_action": (
                    "Ask the employee for the meeting purpose. "
                    "Do not call book_room until it is provided."
                )
            }

        if normalized_purpose in generic_purposes:

            return {
                "valid": False,
                "message": "A specific meeting purpose is required.",
                "next_action": (
                    "Ask the employee what the meeting is about. "
                    "Do not use a generic default purpose."
                )
            }

        if normalized_purpose not in normalized_message:

            return {
                "valid": False,
                "message": (
                    "The meeting purpose was not provided "
                    "in the latest employee message."
                ),
                "next_action": (
                    "Ask the employee to provide the meeting purpose. "
                    "Do not invent or assume one."
                )
            }

        return {
            "valid": True
        }

    # -----------------------------------------
    # CHAT: THINK -> ACT -> OBSERVE
    # -----------------------------------------

    async def chat(self, user_message):

        # Save the employee's message.
        self.contents.append(
            types.Content(
                role="user",
                parts=[
                    types.Part.from_text(
                        text=user_message
                    )
                ]
            )
        )

        gemini_tools = await self.get_gemini_tools()

        # Availability checks are valid only within this request.
        availability_checks = {}

        for step in range(MAX_STEPS):

            print(
                f"\n[Agent Step {step + 1}/{MAX_STEPS}] Thinking..."
            )

            # Generate Gemini response with retry protection.
            response = self.generate_content_with_retry(
                gemini_tools
            )

            if not response.candidates:

                return (
                    "Gemini did not return a response. "
                    "Please try again."
                )

            model_content = response.candidates[0].content

            # Preserve model response.
            self.contents.append(model_content)

            function_calls = [
                part.function_call
                for part in model_content.parts
                if part.function_call is not None
            ]

            # No tool calls: return normal response.
            if not function_calls:

                return (
                    response.text
                    or "I could not generate a response."
                )

            function_responses = []

            # ---------------------------------
            # PROCESS MCP TOOL CALLS
            # ---------------------------------

            for function_call in function_calls:

                tool_name = function_call.name

                arguments = dict(
                    function_call.args or {}
                )

                print(
                    f"[Agent Action] Processing MCP tool: {tool_name}"
                )

                # ---------------------------------
                # BOOKING SAFETY VALIDATION
                # ---------------------------------

                if tool_name == "book_room":

                    requested_key = self.availability_key(
                        arguments
                    )

                    checked_rooms = availability_checks.get(
                        requested_key
                    )

                    # A matching availability check is mandatory.
                    if checked_rooms is None:

                        validation = {
                            "valid": False,
                            "message": (
                                "Booking blocked: availability has not "
                                "been checked for this date, time "
                                "and attendee count."
                            ),
                            "next_action": (
                                "Call search_available_rooms first "
                                "using the exact booking date, "
                                "start time, end time and attendee count."
                            )
                        }

                    # Requested room must be in available results.
                    elif self.normalize_text(
                        arguments.get("room_name")
                    ) not in checked_rooms:

                        validation = {
                            "valid": False,
                            "message": (
                                "Booking blocked: the requested room "
                                "was not found in the availability results."
                            ),
                            "next_action": (
                                "Suggest a room returned by "
                                "search_available_rooms or ask the "
                                "employee to choose another room."
                            )
                        }

                    else:

                        validation = self.validate_booking_tool_call(
                            arguments=arguments,
                            user_message=user_message
                        )

                    if not validation["valid"]:

                        print(
                            "[Agent Guard] Booking blocked: "
                            + validation["message"]
                        )

                        tool_output = {
                            "content": json.dumps({
                                "isError": True,
                                "message": validation["message"],
                                "next_action": validation["next_action"]
                            }),
                            "is_error": True
                        }

                    else:

                        print(
                            "[Agent Action] Calling MCP tool: book_room"
                        )

                        try:

                            result = await self.mcp_client.call_tool(
                                tool_name,
                                arguments
                            )

                            tool_output = self.extract_tool_result(
                                result
                            )

                        except Exception as error:

                            tool_output = {
                                "content": (
                                    f"Tool execution failed: "
                                    f"{type(error).__name__}: {error}"
                                ),
                                "is_error": True
                            }

                # ---------------------------------
                # OTHER MCP TOOLS
                # ---------------------------------

                else:

                    print(
                        f"[Agent Action] Calling MCP tool: {tool_name}"
                    )

                    try:

                        result = await self.mcp_client.call_tool(
                            tool_name,
                            arguments
                        )

                        tool_output = self.extract_tool_result(
                            result
                        )

                    except Exception as error:

                        tool_output = {
                            "content": (
                                f"Tool execution failed: "
                                f"{type(error).__name__}: {error}"
                            ),
                            "is_error": True
                        }

                # ---------------------------------
                # RECORD AVAILABILITY RESULT
                # ---------------------------------

                if (
                    tool_name == "search_available_rooms"
                    and not tool_output["is_error"]
                ):

                    try:

                        search_data = json.loads(
                            tool_output["content"]
                        )

                        available_rooms = search_data.get(
                            "available_rooms",
                            []
                        )

                        room_names = {
                            self.normalize_text(
                                room.get("room_name")
                            )
                            for room in available_rooms
                            if isinstance(room, dict)
                        }

                        if not search_data.get("isError", False):

                            availability_checks[
                                self.availability_key(arguments)
                            ] = room_names

                        print(
                            "[Agent Guard] Availability result recorded: "
                            f"{len(room_names)} rooms."
                        )

                    except (
                        json.JSONDecodeError,
                        AttributeError,
                        TypeError
                    ):

                        print(
                            "[Agent Guard] Could not verify availability "
                            "result. Booking will remain blocked."
                        )

                print(
                    f"[Agent Observation] {tool_name} completed."
                )

                function_responses.append(
                    types.Part.from_function_response(
                        name=tool_name,
                        response={
                            "result": tool_output["content"],
                            "is_error": tool_output["is_error"]
                        }
                    )
                )

            # Return MCP observations to Gemini.
            self.contents.append(
                types.Content(
                    role="tool",
                    parts=function_responses
                )
            )

        return (
            "I reached the maximum of 8 agent steps. "
            "Please try a simpler request."
        )

    # -----------------------------------------
    # RESET CONVERSATION
    # -----------------------------------------

    def reset_conversation(self):

        self.contents = []

    # -----------------------------------------
    # CLOSE GEMINI CLIENT
    # -----------------------------------------

    def close(self):

        self.gemini.close()
