"""Pytest configuration and fixtures."""
import asyncio
from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from radar.models import Base


@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="function")
async def db_session():
    """Create test database session."""
    # Use in-memory SQLite for tests
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)

    # Create tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Create session factory
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    # Yield session
    async with async_session() as session:
        yield session

    # Cleanup
    await engine.dispose()


@pytest.fixture
def sample_text_need_en():
    """Sample text expressing need in English."""
    return "I need an app that can help me track my daily habits and send reminders"


@pytest.fixture
def sample_text_need_es():
    """Sample text expressing need in Spanish."""
    return "Necesito una aplicación para dividir gastos con mis compañeros de piso"


@pytest.fixture
def sample_text_complaint_en():
    """Sample text expressing complaint in English."""
    return "This app is terrible, it crashes all the time and has so many bugs"


@pytest.fixture
def sample_text_complaint_es():
    """Sample text expressing complaint in Spanish."""
    return "Esta app es horrible, no funciona bien y está llena de errores"
