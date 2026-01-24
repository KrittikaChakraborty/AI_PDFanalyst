from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

DATABASE_URL = "postgresql://postgres:100604@localhost:5432/ai_business_analyst"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
