#!/usr/bin/env python3
"""
Database reset script for AI Study Buddy
This script will drop all existing tables and recreate them with the correct schema.
"""

import os
from sqlalchemy import create_engine, text
from decouple import config
from models import Base

# Get database URL
DATABASE_URL = config(
    'DATABASE_URL',
    default='postgresql://user:password@localhost/talktoyournotes'
)

def reset_database():
    """Reset the database by dropping all tables and recreating them."""
    print("Connecting to database...")
    engine = create_engine(DATABASE_URL)
    
    try:
        # Drop all tables
        print("Dropping existing tables...")
        Base.metadata.drop_all(bind=engine)
        print("✓ All tables dropped successfully")
        
        # Create all tables
        print("Creating new tables...")
        Base.metadata.create_all(bind=engine)
        print("✓ All tables created successfully")
        
        print("\nDatabase reset completed successfully!")
        print("You can now run the application with: python run.py")
        
    except Exception as e:
        print(f"Error resetting database: {e}")
        print("\nMake sure:")
        print("1. PostgreSQL is running")
        print("2. The database 'talktoyournotes' exists")
        print("3. Your DATABASE_URL in .env file is correct")
        print("4. You have proper permissions to create/drop tables")

if __name__ == "__main__":
    print("=== AI Study Buddy Database Reset ===")
    print("This will delete ALL existing data!")
    
    response = input("Are you sure you want to continue? (yes/no): ")
    if response.lower() in ['yes', 'y']:
        reset_database()
    else:
        print("Database reset cancelled.") 