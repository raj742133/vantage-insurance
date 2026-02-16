import asyncio
from database import async_session_maker
from models import User, UserRole
from auth_utils import Hash
from sqlalchemy import select

async def seed_users():
    async with async_session_maker() as session:
        # Admin user
        result = await session.execute(select(User).where(User.email == "admin@vantage.ai"))
        admin = result.scalar_one_or_none()
        
        if not admin:
            print("Creating admin user...")
            hashed_password = Hash.hash_password("password123")
            new_admin = User(
                name="Administrator",
                email="admin@vantage.ai",
                password_hash=hashed_password,
                role=UserRole.ADMIN,
                avatar="https://ui-avatars.com/api/?name=Administrator&background=0D8ABC&color=fff"
            )
            session.add(new_admin)
            print("✅ Admin user created: admin@vantage.ai / password123")
        else:
            # Update existing admin user's name if needed
            if admin.name != "Administrator":
                admin.name = "Administrator"
                admin.avatar = "https://ui-avatars.com/api/?name=Administrator&background=0D8ABC&color=fff"
                print("✅ Admin user updated: admin@vantage.ai")
            else:
                print("✅ Admin user already exists: admin@vantage.ai")

        # Test policy holder - james@gmail.com
        result = await session.execute(select(User).where(User.email == "james@gmail.com"))
        user1 = result.scalar_one_or_none()
        
        if not user1:
            print("Creating james@gmail.com user...")
            hashed_password = Hash.hash_password("password123")
            new_user1 = User(
                name="James Doe",
                email="james@gmail.com",
                password_hash=hashed_password,
                role=UserRole.USER,
                avatar="https://ui-avatars.com/api/?name=James+Doe&background=3B82F6&color=fff"
            )
            session.add(new_user1)
            print("✅ User created: james@gmail.com / password123")
        else:
            print("✅ User already exists: james@gmail.com")

        # Test policy holder - raj@gmail.com (update password if exists)
        result = await session.execute(select(User).where(User.email == "raj@gmail.com"))
        raj_user = result.scalar_one_or_none()
        
        if raj_user:
            print("Updating raj@gmail.com password...")
            raj_user.password_hash = Hash.hash_password("password123")
            raj_user.name = "Raj"
            raj_user.role = UserRole.USER
            print("✅ Password reset for raj@gmail.com / password123")
        else:
            print("Creating raj@gmail.com user...")
            hashed_password = Hash.hash_password("password123")
            new_raj = User(
                name="Raj",
                email="raj@gmail.com",
                password_hash=hashed_password,
                role=UserRole.USER,
                avatar="https://ui-avatars.com/api/?name=Raj&background=10B981&color=fff"
            )
            session.add(new_raj)
            print("✅ User created: raj@gmail.com / password123")

        await session.commit()
        print("\n" + "="*50)
        print("Test Credentials:")
        print("="*50)
        print("Admin Login:")
        print("  Email: admin@vantage.ai")
        print("  Password: password123")
        print()
        print("Policy Holder Login:")
        print("  Email: james@gmail.com OR raj@gmail.com")
        print("  Password: password123")
        print("="*50)

if __name__ == "__main__":
    asyncio.run(seed_users())
