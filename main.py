from fastapi import FastAPI, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from models import EventPlan, Conversation, ConversationMessage
from agent import agent
from database import get_supabase, create_conversation, add_message_to_conversation, get_conversations_by_user, get_conversation_by_id, get_messages_by_conversation, get_conversation_with_messages, update_conversation_title
import json
from typing import List, Dict
import re

app = FastAPI(title="AI Event Planner API")

# Enable CORS for Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, restrict this
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": "AI Event Planner API is running"}

@app.post("/chat")
async def chat_endpoint(
    history: List[Dict[str, str]] = Body(...),
    conversation_id: str = Body(default=None),
    user_id: str = Body(default=None)
):
    """
    Conversational endpoint.
    Expects a list of messages: [{"role": "user", "content": "..."}]
    Streams status updates and final response.
    Optionally accepts conversation_id to continue a conversation, or user_id to start a new one.
    """
    from database import create_conversation, get_conversation_by_id

    # Determine if we're continuing an existing conversation or starting a new one
    actual_conversation_id = conversation_id

    if not actual_conversation_id and user_id:
        # Create a new conversation with a default title
        # Extract a title from the first user message or use a default
        first_user_message = next((msg for msg in history if msg.get("role") == "user"), None)
        title = first_user_message.get("content", "New Conversation")[:50] if first_user_message else "New Conversation"
        conversation = create_conversation(user_id, title)
        actual_conversation_id = conversation.id
    elif actual_conversation_id:
        # Validate that the conversation exists
        existing_conversation = get_conversation_by_id(actual_conversation_id)
        if not existing_conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")

    def event_generator():
        # Add user message to conversation if we have a conversation_id
        if actual_conversation_id and history:
            last_message = history[-1]  # Last message should be the user's input
            if last_message.get("role") == "user":
                try:
                    add_message_to_conversation(actual_conversation_id, "user", last_message.get("content", ""))
                except Exception as e:
                    print(f"Error saving user message: {e}")  # Log the error but continue
                    pass

        # Process the chat stream
        for update in agent.chat_stream(history):
            # If we have a message update, save it to the conversation
            if update.get("type") == "message" and actual_conversation_id:
                try:
                    add_message_to_conversation(actual_conversation_id, "assistant", update.get("content", ""))

                    # If this message contains a structured response (JSON), update the conversation title
                    content = update.get("content", "")
                    if "```json" in content:
                        import re
                        match = re.search(r'```json\s*([\s\S]*?)\s*```', content)
                        if match:
                            try:
                                import json as json_lib
                                plan_data = json_lib.loads(match.group(1))
                                title = plan_data.get("title", "Event Plan")
                                update_conversation_title(actual_conversation_id, title)
                            except Exception as e:
                                print(f"Error updating conversation title: {e}")
                                pass  # Continue even if title update fails

                except Exception as e:
                    print(f"Error saving assistant message: {e}")  # Log the error but continue
                    pass  # Continue even if message saving fails

            yield f"data: {json.dumps(update)}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")

@app.post("/events")
async def save_event(event: EventPlan):
    supabase = get_supabase()

    # Exclude 'id' and 'created_at' if they are None so DB generates them
    data = event.model_dump(exclude_none=True)
    result = supabase.table("events").insert(data).execute()
    return result.data

@app.get("/events")
async def get_events(user_id: str):
    supabase = get_supabase()
    data, count = supabase.table("events").select("*").eq("user_id", user_id).execute()
    return data

@app.post("/conversations")
async def create_conversation_endpoint(user_id: str = Body(...), title: str = Body(...)):
    try:
        conversation = create_conversation(user_id, title)
        return conversation
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/conversations/{user_id}")
async def get_conversations(user_id: str):
    try:
        conversations = get_conversations_by_user(user_id)
        return conversations
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/conversations/detail/{conversation_id}")
async def get_conversation(conversation_id: str):
    try:
        from database import get_conversation_by_id, get_messages_by_conversation

        # Get the conversation details
        conversation = get_conversation_by_id(conversation_id)
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")

        # Get all messages for this conversation
        messages = get_messages_by_conversation(conversation_id)

        # Return both the conversation and its messages
        result = conversation.dict()
        result['messages'] = [msg.dict() for msg in messages]
        return result

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/conversations/{conversation_id}/messages")
async def add_message(conversation_id: str, role: str = Body(...), content: str = Body(...)):
    try:
        message = add_message_to_conversation(conversation_id, role, content)
        return message
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/conversations/{conversation_id}/title")
async def update_title(conversation_id: str, title: str = Body(...)):
    try:
        conversation = update_conversation_title(conversation_id, title)
        return conversation
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/users/{user_id}")
async def get_user(user_id: str):
    try:
        from database import get_user_by_id
        user = get_user_by_id(user_id)
        if user:
            return user
        else:
            raise HTTPException(status_code=404, detail="User not found")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)