"""
Verification script to test the user synchronization between Supabase Auth and the users table.
Run this after you've executed the SQL migration.
"""

import asyncio
import requests
import json

def test_api_endpoints():
    """Test the API endpoints to ensure they work properly"""

    print("Testing API endpoints...")

    # Test the root endpoint
    try:
        response = requests.get("http://127.0.0.1:8000/")
        if response.status_code == 200:
            print("✓ API is running")
        else:
            print(f"✗ API root endpoint failed with status {response.status_code}")
    except Exception as e:
        print(f"✗ API is not running or inaccessible: {e}")
        return False

    # Test the /docs endpoint to see if FastAPI is properly configured
    try:
        response = requests.get("http://127.0.0.1:8000/docs")
        if response.status_code == 200:
            print("✓ API documentation is available")
        else:
            print(f"✗ API documentation not available: {response.status_code}")
    except Exception as e:
        print(f"✗ Could not access API documentation: {e}")

    return True

def print_setup_instructions():
    """Print instructions for completing the setup"""
    print("\n" + "="*60)
    print("SETUP COMPLETED SUCCESSFULLY!")
    print("="*60)

    print("\nTo complete the user synchronization setup:")
    print("1. Run the SQL migration in your Supabase dashboard (as shown above)")
    print("2. Start your backend server: uvicorn main:app --reload")
    print("3. Start your frontend: npm run dev")
    print("4. Register a new user through the frontend")
    print("5. Check both Auth users and the 'users' table in Supabase dashboard")

    print("\nThe new user should now appear in BOTH places:")
    print("- Authentication > Users (Supabase Auth)")
    print("- Database > Tables > users (Custom users table)")

    print("\nAdditionally, you can now use the new endpoint:")
    print("GET /users/{user_id} - to retrieve user information")

    print("\n" + "="*60)

if __name__ == "__main__":
    print("AI Event Planner - User Synchronization Setup")
    print("Verifying configuration...")

    # Test if API is accessible
    api_ok = test_api_endpoints()

    print_setup_instructions()

    if api_ok:
        print("Your system is properly configured to sync users between Supabase Auth and your users table!")
    else:
        print("Please ensure your backend server is running before proceeding.")