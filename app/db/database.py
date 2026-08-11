import os
from supabase import create_client, Client
from dotenv import load_dotenv
from app.models.schemas import User, Conversation, ConversationMessage
from typing import Optional, List
import uuid

load_dotenv()

url: str = os.environ.get("SUPABASE_URL", "")
key: str = os.environ.get("SUPABASE_KEY", "")

supabase: Client = create_client(url, key)

def get_supabase():
    return supabase

def get_or_create_user(user_id: str, email: str) -> User:
    """Get existing user or create a new one if not found"""
    supabase_client = get_supabase()

    # Try to get existing user
    response = supabase_client.table("users").select("*").eq("id", user_id).execute()

    if response.data:
        # User exists, return it
        user_data = response.data[0]
        return User(id=user_data['id'], email=user_data['email'])
    else:
        # User doesn't exist, create one (the trigger should handle this automatically)
        # But we'll try to create it manually just in case
        try:
            user_data = {
                "id": user_id,
                "email": email
            }
            result = supabase_client.table("users").insert(user_data).execute()
            if result.data:
                user_record = result.data[0]
                return User(id=user_record['id'], email=user_record['email'])
        except Exception:
            # If insertion fails, it might be due to the trigger already handling it
            # Try fetching again
            response = supabase_client.table("users").select("*").eq("id", user_id).execute()
            if response.data:
                user_data = response.data[0]
                return User(id=user_data['id'], email=user_data['email'])

    raise Exception(f"Could not get or create user with id: {user_id}")

def get_user_by_id(user_id: str) -> Optional[User]:
    """Get user by ID"""
    supabase_client = get_supabase()
    response = supabase_client.table("users").select("*").eq("id", user_id).execute()

    if response.data:
        user_data = response.data[0]
        return User(id=user_data['id'], email=user_data['email'])

    return None

def create_custom_user(email: str, password_hash: str) -> User:
    """Create a new custom user"""
    supabase_client = get_supabase()
    user_id = str(uuid.uuid4())
    user_data = {
        "id": user_id,
        "email": email,
        "password_hash": password_hash
    }
    result = supabase_client.table("users").insert(user_data).execute()
    if result.data:
        user_record = result.data[0]
        return User(id=user_record['id'], email=user_record['email'])
    raise Exception("Could not create user")

def get_user_by_email(email: str) -> Optional[dict]:
    """Get user by email, including password_hash"""
    supabase_client = get_supabase()
    response = supabase_client.table("users").select("*").eq("email", email).execute()
    if response.data:
        return response.data[0]
    return None

def create_conversation(user_id: str, title: str) -> Conversation:
    """Create a new conversation"""
    supabase_client = get_supabase()

    conversation_data = {
        "user_id": user_id,
        "title": title
    }

    result = supabase_client.table("conversations").insert(conversation_data).execute()

    if result.data:
        conv_data = result.data[0]
        return Conversation(
            id=conv_data['id'],
            user_id=conv_data['user_id'],
            title=conv_data['title'],
            created_at=conv_data.get('created_at'),
            updated_at=conv_data.get('updated_at')
        )

    raise Exception(f"Could not create conversation for user: {user_id}")

def add_message_to_conversation(conversation_id: str, role: str, content: str) -> ConversationMessage:
    """Add a message to a conversation"""
    supabase_client = get_supabase()

    message_data = {
        "conversation_id": conversation_id,
        "role": role,
        "content": content
    }

    result = supabase_client.table("conversation_messages").insert(message_data).execute()

    if result.data:
        msg_data = result.data[0]
        return ConversationMessage(
            id=msg_data['id'],
            conversation_id=msg_data['conversation_id'],
            role=msg_data['role'],
            content=msg_data['content'],
            timestamp=msg_data.get('timestamp')
        )

    raise Exception(f"Could not add message to conversation: {conversation_id}")

def get_conversations_by_user(user_id: str) -> List[Conversation]:
    """Get all conversations for a user"""
    supabase_client = get_supabase()

    response = supabase_client.table("conversations").select("*").eq("user_id", user_id).order("updated_at", desc=True).execute()

    conversations = []
    if response.data:
        for conv_data in response.data:
            conversations.append(Conversation(
                id=conv_data['id'],
                user_id=conv_data['user_id'],
                title=conv_data['title'],
                created_at=conv_data.get('created_at'),
                updated_at=conv_data.get('updated_at')
            ))

    return conversations

def get_conversation_by_id(conversation_id: str) -> Optional[Conversation]:
    """Get a specific conversation by ID"""
    supabase_client = get_supabase()

    response = supabase_client.table("conversations").select("*").eq("id", conversation_id).execute()

    if response.data:
        conv_data = response.data[0]
        return Conversation(
            id=conv_data['id'],
            user_id=conv_data['user_id'],
            title=conv_data['title'],
            created_at=conv_data.get('created_at'),
            updated_at=conv_data.get('updated_at')
        )

    return None

def get_messages_by_conversation(conversation_id: str) -> List[ConversationMessage]:
    """Get all messages for a conversation"""
    supabase_client = get_supabase()

    response = supabase_client.table("conversation_messages").select("*").eq("conversation_id", conversation_id).order("timestamp", desc=False).execute()

    messages = []
    if response.data:
        for msg_data in response.data:
            messages.append(ConversationMessage(
                id=msg_data['id'],
                conversation_id=msg_data['conversation_id'],
                role=msg_data['role'],
                content=msg_data['content'],
                timestamp=msg_data.get('timestamp')
            ))

    return messages

def get_conversation_with_messages(conversation_id: str) -> Optional[Conversation]:
    """Get a conversation with all its messages"""
    conversation = get_conversation_by_id(conversation_id)
    if conversation:
        messages = get_messages_by_conversation(conversation_id)
        conversation.messages = messages
        return conversation

    return None

def update_conversation_title(conversation_id: str, title: str) -> Conversation:
    """Update the title of a conversation"""
    supabase_client = get_supabase()

    result = supabase_client.table("conversations").update({"title": title}).eq("id", conversation_id).execute()

    if result.data:
        conv_data = result.data[0]
        return Conversation(
            id=conv_data['id'],
            user_id=conv_data['user_id'],
            title=conv_data['title'],
            created_at=conv_data.get('created_at'),
            updated_at=conv_data.get('updated_at')
        )

    raise Exception(f"Could not update conversation: {conversation_id}")
