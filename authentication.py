import bcrypt

from models import User


def validate_password(password):
    """Raise ValueError if the password is not acceptable."""
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters long.")
    if len(password.encode("utf-8")) > 72:
        raise ValueError("Password must be 72 bytes or fewer.")


def hash_password(password):
    """Return a salted bcrypt hash of the password, as text."""
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def verify_password(password, stored_hash):
    """Return True if the password matches the stored hash."""
    return bcrypt.checkpw(password.encode("utf-8"), stored_hash.encode("utf-8"))


def register_user(db, username, password):
    """Create a new account and return the User."""
    new_user = User(None, username)        
    validate_password(password)            
    password_hash = hash_password(password)
    user_id = db.add_user(new_user.username, password_hash)
    return User(user_id, new_user.username, password_hash)


def login_user(db, username, password):
    """Return the User if the login is correct, otherwise raise ValueError."""
    row = db.get_user_by_username(username.strip())
    if row is None or not verify_password(password, row[2]):
        raise ValueError("Invalid username or password.")
    return User(row[0], row[1], row[2])


if __name__ == "__main__":
    from database import AnimeDatabase

    db = AnimeDatabase()
    db.create_tables()

    print(hash_password("secret123") == hash_password("secret123"))
    h = hash_password("secret123")
    print(h[:7], len(h))
    print(verify_password("secret123", h))
    print(verify_password("wrong", h))

    try:
        print("Registered:", register_user(db, "demo_user", "password123"))
    except ValueError as error:
        print("Register failed:", error)

    try:
        print("Logged in:", login_user(db, "demo_user", "password123"))
    except ValueError as error:
        print("Login failed:", error)

    try:
        login_user(db, "demo_user", "wrongpass")
    except ValueError as error:
        print("Login failed:", error)