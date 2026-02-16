# Test Login Credentials

## Policy Holder (User Role)

**Option 1:**
- Email: `raj@gmail.com`
- Password: `password123`

**Option 2:**
- Email: `james@gmail.com`
- Password: `password123`

## Admin Portal

- Email: `admin@vantage.ai`
- Password: `password123`

---

## Re-seeding Users

If you need to reset passwords or recreate test users, run:

```bash
cd server
python seed_users.py
```

This will:
- Create admin@vantage.ai if it doesn't exist
- Create james@gmail.com if it doesn't exist
- Reset raj@gmail.com password if it exists (or create it)

All users will have password: `password123`
