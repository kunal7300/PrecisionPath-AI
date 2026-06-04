from pymongo import MongoClient
import logging
from ..core.config import settings
import datetime

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def create_database_indexes():
    """
    Create required indexes for MongoDB collections
    """
    try:
        client = MongoClient(settings.DATABASE_URL)
        db = client[settings.MONGO_DB]
        
        logger.info("Creating database indexes...")
        
        # User collection indexes
        db.users.create_index("email", unique=True)
        db.users.create_index("username", unique=True)
        
        # Scan collection indexes
        db.scans.create_index("user_id")
        db.scans.create_index("scan_date")
        db.scans.create_index([("scan_type", 1), ("user_id", 1)])
        
        # Billing collection indexes
        db.billing.create_index("user_id")
        db.billing.create_index("transaction_date")
        
        logger.info("Database indexes created successfully")
        
    except Exception as e:
        logger.error(f"Error creating database indexes: {str(e)}")
        raise
    finally:
        client.close()

def create_admin_user():
    """
    Create default admin user if it doesn't exist
    """
    try:
        from ..core.security import get_password_hash
        
        client = MongoClient(settings.DATABASE_URL)
        db = client[settings.MONGO_DB]
        
        # Check if admin user exists
        admin = db.users.find_one({"email": settings.FIRST_ADMIN_EMAIL})
        
        if not admin:
            logger.info("Creating default admin user...")
            
            # Create admin user
            admin_user = {
                "email": settings.FIRST_ADMIN_EMAIL,
                "username": settings.FIRST_ADMIN_USERNAME,
                "hashed_password": get_password_hash(settings.FIRST_ADMIN_PASSWORD),
                "full_name": "System Administrator",
                "role": "admin",
                "is_active": True,
                "created_at": datetime.datetime.utcnow(),
                "updated_at": datetime.datetime.utcnow()
            }
            
            db.users.insert_one(admin_user)
            logger.info("Admin user created successfully")
        else:
            logger.info("Admin user already exists")
            
    except Exception as e:
        logger.error(f"Error creating admin user: {str(e)}")
        raise
    finally:
        client.close()

def apply_migrations():
    """
    Apply all database migrations
    """
    logger.info("Applying database migrations...")
    
    # Create database indexes
    create_database_indexes()
    
    # Create admin user
    create_admin_user()
    
    logger.info("All migrations applied successfully")

if __name__ == "__main__":
    apply_migrations()
