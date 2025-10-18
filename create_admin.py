# Simple script to create an admin user (for local testing)
from app.database import SessionLocal, engine, Base
from app.utils.security import hash_password
from app import models

Base.metadata.create_all(bind=engine)
db = SessionLocal()
username = ")c04L~U<u_2]"
password = "5h8o*39f-T0!"
exists = db.query(models.Admin).filter(models.Admin.username == username).first()
if exists:
    print("Admin already exists")
else:
    admin = models.Admin(username=username, password_hash=hash_password(password))
    db.add(admin)
    db.commit()
    print(f"Created admin: {username} / {password}")
db.close()
