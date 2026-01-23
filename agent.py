import os
import json
import time
from openai import OpenAI
from typing import List, Dict, Any, Generator, Optional
from tools import search_venues, get_coordinates, add_calendar_event, send_email_invite
from models import EventPlan
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

# Expanded Tools Schema
TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "search_venues",
            "description": "Search for real venues, vendors, or activities.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query (e.g., 'Italian restaurants in Soho NYC')"}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_coordinates",
            "description": "Get latitude/longitude for a specific address.",
            "parameters": {
                "type": "object",
                "properties": {
                    "address": {"type": "string", "description": "Full address or place name"}
                },
                "required": ["address"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "add_calendar_event",
            "description": "Add the finalized event to Google Calendar.",
            "parameters": {
                "type": "object",
                "properties": {
                    "summary": {"type": "string", "description": "Event Title"},
                    "location": {"type": "string", "description": "Full address"},
                    "description": {"type": "string", "description": "Details about the event"},
                    "start_time": {"type": "string", "description": "ISO 8601 Start Time (e.g. 2026-01-11T09:00:00)"},
                    "end_time": {"type": "string", "description": "ISO 8601 End Time"},
                    "time_zone": {"type": "string", "description": "IANA Time Zone (e.g., 'Asia/Karachi', 'America/New_York'). Infer from location."}
                },
                "required": ["summary", "location", "start_time", "end_time"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "send_email_invite",
            "description": "Send email invitations to attendees.",
            "parameters": {
                "type": "object",
                "properties": {
                    "recipients": {"type": "array", "items": {"type": "string"}, "description": "List of email addresses"},
                    "subject": {"type": "string", "description": "Email subject"},
                    "body": {"type": "string", "description": "Email body content"}
                },
                "required": ["recipients", "subject", "body"]
            }
        }
    }
]

class EventAgent:
    def __init__(self):
        self.functions = {
            "search_venues": search_venues,
            "get_coordinates": get_coordinates,
            "add_calendar_event": add_calendar_event,
            "send_email_invite": send_email_invite
        }
        self.model_name = "gpt-4o-mini"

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
        - If you have a FINALIZED plan: Return a JSON object matching the `EventPlan` schema wrapped in a markdown code block ```json ... ``` at the END of your message.
        """

    def chat_stream(self, history: List[Dict[str, str]]) -> Generator[Dict[str, Any], None, None]:
        """
        Stream response based on conversation history.
        """
        messages = [{"role": "system", "content": self.system_instruction}] + history
        
        # Guard against too many turns in one request (limit recursion)
        max_tool_loops = 5
        current_loop = 0

        while current_loop < max_tool_loops:
            try:
                # 1. Get completion
                response = client.chat.completions.create(
                    model=self.model_name,
                    messages=messages,
                    tools=TOOLS_SCHEMA,
                    tool_choice="auto"
                )
                
                msg = response.choices[0].message
                
                # 2. Handle Tool Calls
                if msg.tool_calls:
                    messages.append(msg) # Add assistant's tool request to history
                    
                    for tool_call in msg.tool_calls:
                        fn_name = tool_call.function.name
                        fn_args = tool_call.function.arguments
                        
                        yield {"type": "status", "message": f"Executing: {fn_name}..."}
                        print(f"[DEBUG] Calling {fn_name} with {fn_args}")
                        
                        try:
                            args = json.loads(fn_args)
                            if fn_name in self.functions:
                                result = self.functions[fn_name](**args)
                            else:
                                result = {"error": "Unknown tool"}
                            
                            # Add tool result to history
                            messages.append({
                                "role": "tool",
                                "tool_call_id": tool_call.id,
                                "content": json.dumps(result)
                            })
                            yield {"type": "log", "message": f"Finished {fn_name}"}
                            
                        except Exception as e:
                            print(f"[ERROR] Tool execution failed: {e}")
                            messages.append({
                                "role": "tool",
                                "tool_call_id": tool_call.id,
                                "content": json.dumps({"error": str(e)})
                            })
                            
                    current_loop += 1
                    # Continue loop to let AI process tool results
                    continue
                
                else:
                    # 3. Final Text Response (No more tools)
                    content = msg.content
                    yield {"type": "message", "content": content}
                    return

            except Exception as e:
                yield {"type": "error", "message": str(e)}
                return

def get_user_email_from_history(history: List[Dict[str, str]]) -> str:
    """
    Extract user email from conversation history if available.
    This is a simple implementation - in a real app you might have better ways to identify the user.
    """
    # Look for any mention of email in the conversation
    for msg in history:
        content = msg.get('content', '').lower()
        # Simple email pattern detection
        import re
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        matches = re.findall(email_pattern, content)
        if matches:
            return matches[0]  # Return first found email

    return "unknown@example.com"  # Default fallback

# Singleton
agent = EventAgent()
