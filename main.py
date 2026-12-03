
import asyncio

from dotenv import load_dotenv

from client.mcp_client import MCPBookingClient
from agent.agent import MeetingRoomAgent


async def main():

    load_dotenv()

    mcp_client = MCPBookingClient()
    agent = None

    try:

        await mcp_client.connect()

        agent = MeetingRoomAgent(mcp_client)

        print("\n======================================")
        print("   GEMINI MEETING ROOM BOOKING AGENT")
        print("======================================")

        print("Type 'exit' to stop the assistant.")
        print("Type 'reset' to start a new conversation.")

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

    except Exception as error:

        print(
            "\nApplication error:",
            type(error).__name__,
            str(error)
        )

    finally:

        if agent is not None:
            agent.close()

        await mcp_client.close()


if __name__ == "__main__":
    asyncio.run(main())
