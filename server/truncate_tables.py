"""
Truncate all database tables except the users table.
This will delete all data from policies, claims, documents, fraud_alerts, and user_notifications.
The users table will be preserved with all user accounts intact.
"""

import asyncio
from sqlalchemy import text
from database import async_session_maker, engine
from models import Base

# Tables to truncate (all except 'users')
TABLES_TO_TRUNCATE = [
    "user_notifications",
    "fraud_alerts", 
    "documents",
    "claims",
    "policies",
]


async def truncate_tables():
    """Truncate all tables except users table."""
    
    print("="*70)
    print("DATABASE TRUNCATION SCRIPT")
    print("="*70)
    print("\n⚠️  WARNING: This will DELETE ALL DATA from the following tables:")
    for table in TABLES_TO_TRUNCATE:
        print(f"   - {table}")
    print("\n✅ PRESERVED: users table (all user accounts will remain)")
    print("="*70)
    
    # Ask for confirmation
    confirmation = input("\nType 'YES' to confirm truncation: ")
    if confirmation.strip().upper() != "YES":
        print("\n❌ Operation cancelled.")
        return
    
    async with async_session_maker() as session:
        try:
            print("\n🔄 Starting truncation process...\n")
            
            # Disable foreign key constraints temporarily (SQLite specific)
            await session.execute(text("PRAGMA foreign_keys = OFF"))
            
            # Truncate each table
            for table_name in TABLES_TO_TRUNCATE:
                print(f"   Truncating {table_name}...", end=" ")
                await session.execute(text(f"DELETE FROM {table_name}"))
                print("✓")
            
            # Re-enable foreign key constraints
            await session.execute(text("PRAGMA foreign_keys = ON"))
            
            # Commit the transaction
            await session.commit()
            
            print("\n" + "="*70)
            print("✅ SUCCESS: All tables truncated except 'users'")
            print("="*70)
            
            # Show remaining records
            print("\n📊 Remaining data:")
            result = await session.execute(text("SELECT COUNT(*) FROM users"))
            user_count = result.scalar()
            print(f"   Users: {user_count} accounts preserved")
            
            for table_name in TABLES_TO_TRUNCATE:
                result = await session.execute(text(f"SELECT COUNT(*) FROM {table_name}"))
                count = result.scalar()
                print(f"   {table_name}: {count} records")
            
            print("\n✨ Database truncation completed successfully!")
            
        except Exception as e:
            await session.rollback()
            print(f"\n❌ ERROR during truncation: {e}")
            raise
        finally:
            await session.close()


async def main():
    """Main entry point."""
    try:
        await truncate_tables()
    except KeyboardInterrupt:
        print("\n\n❌ Operation cancelled by user.")
    except Exception as e:
        print(f"\n❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
