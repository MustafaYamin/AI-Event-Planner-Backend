import os
import json
import time
from google import genai
from google.genai import types
from typing import List, Dict, Any, Generator, Optional
from app.services.tools import search_venues, get_coordinates, add_calendar_event, send_email_invite
from dotenv import load_dotenv

load_dotenv()

class EventAgent:
    def __init__(self):
        self.functions = {
            "search_venues": search_venues,
            "get_coordinates": get_coordinates,
            "add_calendar_event": add_calendar_event,
            "send_email_invite": send_email_invite
        }
        self.model_name = "gemini-2.5-flash"
        
        # Initialize Gemini Client
        # It automatically picks up GEMINI_API_KEY from environment
        self.client = genai.Client()

        self.system_instruction = """
        You are an expert AI Event Organizer.
        
        **Persona:**
        - You are helpful, professional, and resourceful.
        - You can handle casual conversation (e.g., "Hi", "How are you") naturally without demanding event details immediately.
        
        **Workflow (Only when planning an event):**
        1. **Input Gathering:** IF the user wants to plan an event, check for [Event Type, Location, Budget]. 
           - If missing, ask for them politely *in the context of planning*.
           - Example: User says "Plan a party", you ask "Sure! Where will it be and what's your budget?"
        2. **Research:** Use `search_venues` to find REAL options. Do not hallucinate.
        3. **Refinement:** Ask the user to confirm their choice.
        4. **Action Phase:**
           - **Calendar:** use `add_calendar_event` to schedule.
           - **Email:** BEFORE sending invites, you MUST ask the user: "Please provide the email addresses of the attendees."
           - **Only** once you have the real email list, use `send_email_invite`.
        
        **CRITICAL: Time Zones**
        - Always infer the correct IANA Time Zone from the event location (e.g., "Asia/Karachi" for Pakistan).
        - Pass this `time_zone` to the `add_calendar_event` tool.
        
        **Output Format:**
        - If asking questions/chatting: Return plain text.
        - If you have a FINALIZED plan: Return a JSON object wrapped in a markdown code block ```json ... ``` at the END of your message.
        - The JSON must EXACTLY match this schema:
          {
            "title": "String",
            "description": "String",
            "date": "String (e.g. 2026-05-20)",
            "location": "String",
            "budget": 5000.0, // MUST BE A NUMBER, NO $ SIGNS
            "itinerary": [
              {
                "time": "String (e.g. 09:00 AM)",
                "activity": "String",
                "location": "String",
                "description": "String",
                "estimated_cost": 50.0 // MUST BE A NUMBER
              }
            ]
          }
        """

    def chat_stream(self, history: List[Dict[str, str]]) -> Generator[Dict[str, Any], None, None]:
        """
        Stream response based on conversation history.
        """
        # Convert history dicts into Gemini Content objects
        contents = []
        for msg in history:
            role = "model" if msg["role"] == "assistant" else msg["role"]
            contents.append(
                types.Content(
                    role=role, 
                    parts=[types.Part.from_text(text=msg["content"])]
                )
            )
        
        # Guard against too many turns in one request (limit recursion)
        max_tool_loops = 5
        current_loop = 0

        while current_loop < max_tool_loops:
            try:
                # 1. Get completion
                config = types.GenerateContentConfig(
                    system_instruction=self.system_instruction,
                    tools=[search_venues, get_coordinates, add_calendar_event, send_email_invite],
                )
                
                response = self.client.models.generate_content(
                    model=self.model_name,
                    contents=contents,
                    config=config
                )
                
                # Add the assistant's response to history
                if response.candidates and response.candidates[0].content:
                    contents.append(response.candidates[0].content)
                else:
                    yield {"type": "error", "message": "Failed to get response from Gemini."}
                    return
                
                # 2. Handle Tool Calls
                if response.function_calls:
                    for fc in response.function_calls:
                        fn_name = fc.name
                        fn_args = fc.args
                        
                        yield {"type": "status", "message": f"Executing: {fn_name}..."}
                        print(f"[DEBUG] Calling {fn_name} with {fn_args}")
                        
                        try:
                            # fn_args is already a dictionary parsed by the SDK
                            if fn_name in self.functions:
                                result = self.functions[fn_name](**fn_args)
                            else:
                                result = {"error": "Unknown tool"}
                            
                            # Add tool result to history as a Part.from_function_response
                            contents.append(
                                types.Content(
                                    role="user",
                                    parts=[types.Part.from_function_response(name=fn_name, response=result)]
                                )
                            )
                            yield {"type": "log", "message": f"Finished {fn_name}"}
                            
                        except Exception as e:
                            print(f"[ERROR] Tool execution failed: {e}")
                            contents.append(
                                types.Content(
                                    role="user",
                                    parts=[types.Part.from_function_response(name=fn_name, response={"error": str(e)})]
                                )
                            )
                            
                    current_loop += 1
                    # Continue loop to let AI process tool results
                    continue
                
                else:
                    # 3. Final Text Response (No more tools)
                    yield {"type": "message", "content": response.text}
                    return

            except Exception as e:
                yield {"type": "error", "message": str(e)}
                return

def get_user_email_from_history(history: List[Dict[str, str]]) -> str:
    """
    Extract user email from conversation history if available.
    """
    import re
    for msg in history:
        content = msg.get('content', '').lower()
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        matches = re.findall(email_pattern, content)
        if matches:
            return matches[0]

    return "unknown@example.com"

# Singleton
agent = EventAgent()
