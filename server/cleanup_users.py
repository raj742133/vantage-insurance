"""
Delete all users from the users table except admin@vantage.ai
This will preserve only the admin account and remove all other user accounts.
"""

import asyncio
from sqlalchemy import text
from database import async_session_maker


async def delete_non_admin_users():
    """Delete all users except admin@vantage.ai."""
    
    print("="*70)
    print("USER CLEANUP SCRIPT")
    print("="*70)
    print("\n⚠️  WARNING: This will DELETE ALL USER ACCOUNTS except:")
    print("   ✅ admin@vantage.ai")
    print("\n❌ All other user accounts will be permanently removed.")
    print("="*70)
    
    # Ask for confirmation
    confirmation = input("\nType 'YES' to confirm deletion: ")
    if confirmation.strip().upper() != "YES":
        print("\n❌ Operation cancelled.")
        return
    
    async with async_session_maker() as session:
        try:
            print("\n🔄 Starting user cleanup process...\n")
            
            # First, show current users
            print("📊 Current users in database:")
            result = await session.execute(text("SELECT email, name, role FROM users"))
            users = result.fetchall()
            for email, name, role in users:
                print(f"   - {email} ({name}) [{role}]")
            
            print(f"\nTotal users: {len(users)}")
            
            # Delete all users except admin@vantage.ai
            print("\n🗑️  Deleting non-admin users...", end=" ")
            result = await session.execute(
                text("DELETE FROM users WHERE email != 'admin@vantage.ai'")
            )
            deleted_count = result.rowcount
            print(f"✓ ({deleted_count} users deleted)")
            
            # Commit the transaction
            await session.commit()
            
            print("\n" + "="*70)
            print("✅ SUCCESS: User cleanup completed")
            print("="*70)
            
            # Show remaining users
            print("\n📊 Remaining users:")
            result = await session.execute(text("SELECT email, name, role FROM users"))
            remaining_users = result.fetchall()
            for email, name, role in remaining_users:
                print(f"   ✅ {email} ({name}) [{role}]")
            
            print(f"\nTotal remaining: {len(remaining_users)} user(s)")
            print("\n✨ User cleanup completed successfully!")
            
        except Exception as e:
            await session.rollback()
            print(f"\n❌ ERROR during cleanup: {e}")
            raise
        finally:
            await session.close()


async def main():
    """Main entry point."""
    try:
        await delete_non_admin_users()
    except KeyboardInterrupt:
        print("\n\n❌ Operation cancelled by user.")
    except Exception as e:
        print(f"\n❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
