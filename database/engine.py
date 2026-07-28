"""Engine SQLAlchemy — utilisateur PROPRIÉTAIRE (lecture + écriture)."""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from collector.config import config

ENGINE = create_engine(config.DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=ENGINE)