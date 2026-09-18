import pytest
from sqlalchemy.orm import sessionmaker

from backend.app.db.session import get_engine


@pytest.fixture
def test_engine(tmp_path):
    db_path = tmp_path / "test.db"
    engine = get_engine(f"sqlite:///{db_path}")
    yield engine
    engine.dispose()


@pytest.fixture
def db_session(test_engine):
    Session = sessionmaker(bind=test_engine)
    session = Session()
    yield session
    session.close()
