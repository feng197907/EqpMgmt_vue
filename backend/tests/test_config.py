from pathlib import Path

from sqlalchemy.engine import make_url

from backend.app.core.config import Settings


def test_database_defaults_to_project_sqlite_file(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)

    url = make_url(Settings().SQLALCHEMY_DATABASE_URL)

    assert url.drivername == "sqlite"
    assert Path(url.database).name == "dms.db"
    assert Path(url.database).is_absolute()


def test_database_url_can_select_mysql(monkeypatch):
    mysql_url = "mysql+pymysql://dms_user:secret@127.0.0.1:3306/dms_db"
    monkeypatch.setenv("DATABASE_URL", mysql_url)

    assert Settings().SQLALCHEMY_DATABASE_URL == mysql_url
