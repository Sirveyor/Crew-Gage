from app.db.connection import engine
from app.db.base import Base

# Import all models so SQLAlchemy registers them before create_all()
import app.models  # noqa: F401


def init_db():
    print("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully.")


if __name__ == "__main__":
    init_db()
