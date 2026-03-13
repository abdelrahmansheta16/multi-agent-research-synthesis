from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.models.base import Base

# Import all models so they are registered with Base.metadata
from app.models.document import Document  # noqa: F401
from app.models.session import ResearchSession  # noqa: F401
from app.models.run import ResearchRun, Subquestion  # noqa: F401
from app.models.evidence import EvidenceSet, EvidenceItem  # noqa: F401
from app.models.draft import Draft  # noqa: F401
from app.models.report import FinalReport  # noqa: F401
from app.models.evaluation import EvaluationRun  # noqa: F401

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection, target_metadata=target_metadata
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
