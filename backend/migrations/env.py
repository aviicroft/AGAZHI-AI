from alembic import context
from schema_v1 import db, meta

with db.begin() as conn:
    context.configure(connection=conn, target_metadata=meta)
    context.run_migrations()
