import os
from supabase import create_client, Client
from dotenv import load_dotenv

load_dotenv()

# Get Supabase connection details
supabase_url = os.environ.get("SUPABASE_URL", "")
supabase_key = os.environ.get("SUPABASE_KEY", "")  # This should be the service role key

if not supabase_url or not supabase_key:
    print("Missing SUPABASE_URL or SUPABASE_KEY in environment variables")
    exit(1)

try:
    # Create Supabase client
    supabase: Client = create_client(supabase_url, supabase_key)

    print("Creating users table and triggers via Supabase...")

    # Execute the SQL commands using Supabase's RPC functionality or raw SQL
    # Since Supabase client doesn't directly support DDL operations, we'll provide instructions

    print("\nManual Migration Required:")
    print("=" * 40)
    print("Please run the following SQL commands in your Supabase SQL Editor:")
    print()
    print("""
-- Create users table to sync with Supabase Auth
CREATE TABLE IF NOT EXISTS users (
  id TEXT PRIMARY KEY, -- This will match the Supabase Auth user ID
  email TEXT UNIQUE NOT NULL,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create a function to handle new user creation
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER AS $$
BEGIN
  INSERT INTO public.users (id, email, created_at, updated_at)
  VALUES (NEW.id, NEW.email, NOW(), NOW());
  RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Create a trigger to automatically sync new auth users
DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
CREATE TRIGGER on_auth_user_created
  AFTER INSERT ON auth.users
  FOR EACH ROW EXECUTE FUNCTION public.handle_new_user();

-- Create a function to update user data when auth user is updated
CREATE OR REPLACE FUNCTION public.handle_updated_user()
RETURNS TRIGGER AS $$
BEGIN
  UPDATE public.users
  SET email = NEW.email, updated_at = NOW()
  WHERE id = NEW.id;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

DROP TRIGGER IF EXISTS on_auth_user_updated ON auth.users;
CREATE TRIGGER on_auth_user_updated
  AFTER UPDATE ON auth.users
  FOR EACH ROW EXECUTE FUNCTION public.handle_updated_user();

-- Grant necessary permissions
GRANT SELECT, INSERT, UPDATE ON TABLE public.users TO authenticator;
GRANT USAGE ON SCHEMA public TO service_role;
GRANT ALL ON TABLE public.users TO service_role;
    """)
    print("=" * 40)
    print("\nTo do this:")
    print("1. Go to your Supabase dashboard")
    print("2. Navigate to your project")
    print("3. Click on 'SQL' in the sidebar")
    print("4. Click on 'New query'")
    print("5. Paste the above SQL commands")
    print("6. Click 'Run' to execute the commands")
    print("\nAfter running this migration, users will appear in both the Auth section and the users table.")

except Exception as e:
    print(f"Error setting up migration: {str(e)}")