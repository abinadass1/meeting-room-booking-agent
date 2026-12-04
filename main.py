
import asyncio
from pathlib import Path

from dotenv import load_dotenv

# -------------------------------------------------
# LOAD ENVIRONMENT VARIABLES
# -------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
ENV_FILE = BASE_DIR / ".env"

load_dotenv(dotenv_path=ENV_FILE, override=True)


# -------------------------------------------------
# IMPORT PROJECT MODULES
# -------------------------------------------------

from client.mcp_client import MCPBookingClient
from agent.agent import MeetingRoomAgent


# -------------------------------------------------
# MAIN APPLICATION
# -------------------------------------------------

async def main():

    mcp_client = MCPBookingClient()
    agent = None

    try:

        # Connect to MCP server.
        await mcp_client.connect()

        # Initialize Gemini agent after loading .env.
        agent = MeetingRoomAgent(mcp_client)

        print("\n======================================")
        print("   GEMINI MEETING ROOM BOOKING AGENT")
        print("======================================")

        print("Type 'exit' to stop the assistant.")
        print("Type 'reset' to start a new conversation.")

        # Interactive conversation loop.
        while True:

            user_message = input("\nYou: ").strip()

            if user_message.lower() in ["exit", "quit"]:

                print("Assistant: Goodbye!")
                break

            if user_message.lower() == "reset":

                agent.reset_conversation()

                print("Assistant: Conversation history cleared.")
                continue

            if not user_message:
                continue

            try:

                response = await agent.chat(user_message)

                print("\nAssistant:", response)

            except Exception as error:

                print(
                    "\nAssistant error:",
                    type(error).__name__,
                    str(error)
                )

    except KeyboardInterrupt:

        print("\nApplication interrupted by user.")

    except Exception as error:

        print(
            "\nApplication error:",
            type(error).__name__,
            str(error)
        )

    finally:

        # Always close the MCP connection.
        await mcp_client.close()

        print("MCP connection closed.")


# -------------------------------------------------
# APPLICATION ENTRY POINT
# -------------------------------------------------

if __name__ == "__main__":

    asyncio.run(main())
