from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Get database URL from environment variable
DATABASE_URL = os.getenv("DATABASE_URL")

# Create database engine
# This is the main connection to PostgreSQL
engine = create_engine(DATABASE_URL)

# Create session factory
# Sessions are used to interact with database
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for all database models
Base = declarative_base()


# Dependency function to get database session
def get_db():
    # This function provides a database session to routes.
    # It ensures the session is properly closed after use.
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
