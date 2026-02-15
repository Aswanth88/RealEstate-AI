# create_owner.py
from database import init_db, create_user
init_db()
owner_id = create_user(
    email="owner@example.com",
    name="John Owner",
    role="owner",
    phone="+1234567890"
)
print(f"Owner created with ID: {owner_id}")