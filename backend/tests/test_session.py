from sqlalchemy import text

from backend.app.db.session import get_engine


def test_get_engine_connects(tmp_path):
    engine = get_engine(f"sqlite:///{tmp_path / 'connect_test.db'}")
    with engine.connect() as conn:
        result = conn.execute(text("SELECT 1"))
        assert result.scalar() == 1
    engine.dispose()
