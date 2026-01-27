from sqlalchemy import create_engine, Column, Integer, String, Float, Table, MetaData
from sqlalchemy.orm import sessionmaker

ENGINE = create_engine("sqlite:///codelens_ai.db", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=ENGINE)
metadata = MetaData()

models_table = Table(
    "models",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("name", String, unique=True),
    Column("version", String),
    Column("score", Float),
)

def init_db():
    metadata.create_all(ENGINE)
