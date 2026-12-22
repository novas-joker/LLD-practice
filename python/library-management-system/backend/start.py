from alembic import command
from alembic.config import Config
import uvicorn

from seed import seed_database


def start() -> None:
    config = Config("alembic.ini")
    command.upgrade(config, "head")
    seed_database()
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000)


if __name__ == "__main__":
    start()
