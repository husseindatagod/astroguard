from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, mapped_column, Mapped
from sqlalchemy import Text, Float, DateTime, JSON, Integer, String, func, text
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime
import ssl
import uuid
from core.config import settings

# Try to import pgvector, fall back to JSON if not available
try:
    from pgvector.sqlalchemy import Vector
    PGVECTOR_AVAILABLE = True
    EMBEDDING_DIM = 384
except ImportError:
    Vector = None
    PGVECTOR_AVAILABLE = False
    EMBEDDING_DIM = 384

# Create SSL context for asyncpg - skip SSL for localhost
connect_args = {}
if "localhost" not in settings.database_url and "127.0.0.1" not in settings.database_url:
    ssl_context = ssl.create_default_context()
    ssl_context.check_hostname = True
    ssl_context.verify_mode = ssl.CERT_REQUIRED
    connect_args = {"ssl": ssl_context}
else:
    connect_args = {"ssl": False}

engine = create_async_engine(
    settings.database_url,
    echo=False,
    pool_size=10,
    max_overflow=20,
    connect_args=connect_args
)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class Document(Base):
    """Knowledge base documents for RAG."""
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    doc_id: Mapped[str] = mapped_column(UUID(as_uuid=True), default=uuid.uuid4, unique=True)
    title: Mapped[str] = mapped_column(String(500))
    content: Mapped[str] = mapped_column(Text)
    source: Mapped[str] = mapped_column(String(200))
    doc_type: Mapped[str] = mapped_column(String(50))  # manual, paper, event, alert
    # Vector embedding: stored as JSON, can use pgvector operators if extension is available
    embedding: Mapped[list] = mapped_column(JSON, nullable=True)
    metadata_: Mapped[dict] = mapped_column("metadata", JSON, default={})
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())


class SolarEvent(Base):
    """Ingested solar weather events from NOAA/NASA."""
    __tablename__ = "solar_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    event_type: Mapped[str] = mapped_column(String(50))  # flare, cme, geomagnetic_storm, solar_wind
    severity: Mapped[str] = mapped_column(String(20))  # low, moderate, high, extreme
    start_time: Mapped[datetime] = mapped_column(DateTime)
    end_time: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    raw_data: Mapped[dict] = mapped_column(JSON)
    kp_index: Mapped[float] = mapped_column(Float, nullable=True)
    flare_class: Mapped[str] = mapped_column(String(10), nullable=True)
    source_url: Mapped[str] = mapped_column(String(500), nullable=True)
    ingested_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())


class Assessment(Base):
    """Stored mission risk assessments."""
    __tablename__ = "assessments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    mission_name: Mapped[str] = mapped_column(String(200))
    orbit_type: Mapped[str] = mapped_column(String(50))
    altitude_km: Mapped[float] = mapped_column(Float)
    overall_risk: Mapped[str] = mapped_column(String(20))
    risk_scores: Mapped[dict] = mapped_column(JSON)
    advisory: Mapped[str] = mapped_column(Text)
    citations: Mapped[list] = mapped_column(JSON, default=[])
    confidence: Mapped[float] = mapped_column(Float)
    agent_trace: Mapped[list] = mapped_column(JSON, default=[])
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())


async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


async def init_db():
    """Initialize database and create all tables. Attempts pgvector extension if available."""
    # Try to enable pgvector extension in a separate connection
    if PGVECTOR_AVAILABLE:
        try:
            async with engine.connect() as conn:
                await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
                await conn.commit()
            print("✓ pgvector extension enabled")
        except Exception as e:
            print(f"⚠ pgvector extension not available, using JSON embeddings: {str(e)[:100]}")
    
    # Create all tables in a fresh transaction
    async with engine.begin() as conn:
        try:
            await conn.run_sync(Base.metadata.create_all)
            print("✓ Database tables created successfully")
        except Exception as e:
            print(f"✗ Error creating tables: {e}")
            raise
