import logging
from motor.motor_asyncio import AsyncIOMotorClient
from ..core.config import settings

class Database:
    client: AsyncIOMotorClient = None
    db = None

db = Database()

async def get_database():
    """Return database connection."""
    return db.db

async def init_db():
    """Initialize database connection."""
    logging.info("Connecting to MongoDB...")
    try:
        # Create MongoDB client
        db.client = AsyncIOMotorClient(settings.DATABASE_URL)
        db.db = db.client.precisionpath
        
        # Verify connection
        await db.db.command("ping")
        logging.info("Connected to MongoDB")
    except Exception as e:
        logging.error(f"Failed to connect to MongoDB: {e}")
        raise
