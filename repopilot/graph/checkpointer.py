"""Durable SQLAlchemy-backed LangGraph checkpoint saver."""

from collections.abc import Iterator, Sequence
from typing import Any

from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.base import (
    BaseCheckpointSaver,
    ChannelVersions,
    Checkpoint,
    CheckpointMetadata,
    CheckpointTuple,
    get_checkpoint_id,
)
from sqlalchemy import Engine, LargeBinary, String, delete, select
from sqlalchemy.orm import Mapped, Session, mapped_column, sessionmaker

from repopilot.db import Base, create_session_factory


class GraphCheckpointRecord(Base):
    """Persisted LangGraph checkpoint snapshot."""

    __tablename__ = "graph_checkpoints"

    thread_id: Mapped[str] = mapped_column(String(120), primary_key=True)
    checkpoint_ns: Mapped[str] = mapped_column(String(120), primary_key=True, default="")
    checkpoint_id: Mapped[str] = mapped_column(String(120), primary_key=True)
    parent_checkpoint_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    checkpoint_type: Mapped[str] = mapped_column(String(64), nullable=False)
    checkpoint_blob: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    metadata_type: Mapped[str] = mapped_column(String(64), nullable=False)
    metadata_blob: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)


class GraphWriteRecord(Base):
    """Persisted LangGraph pending channel writes for a checkpoint."""

    __tablename__ = "graph_checkpoint_writes"

    thread_id: Mapped[str] = mapped_column(String(120), primary_key=True)
    checkpoint_ns: Mapped[str] = mapped_column(String(120), primary_key=True, default="")
    checkpoint_id: Mapped[str] = mapped_column(String(120), primary_key=True)
    task_id: Mapped[str] = mapped_column(String(120), primary_key=True)
    idx: Mapped[int] = mapped_column(primary_key=True)
    channel: Mapped[str] = mapped_column(String(120), nullable=False)
    value_type: Mapped[str] = mapped_column(String(64), nullable=False)
    value_blob: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)


class SQLAlchemyCheckpointSaver(BaseCheckpointSaver[str]):
    """LangGraph checkpointer backed by SQLAlchemy (PostgreSQL / SQLite)."""

    def __init__(self, engine: Engine) -> None:
        super().__init__()
        self._engine = engine
        self._session_factory: sessionmaker[Session] = create_session_factory(engine)
        Base.metadata.create_all(
            engine,
            tables=[
                GraphCheckpointRecord.__table__,  # type: ignore[list-item]
                GraphWriteRecord.__table__,  # type: ignore[list-item]
            ],
        )

    def _to_tuple(
        self,
        session: Session,
        row: GraphCheckpointRecord,
    ) -> CheckpointTuple:
        checkpoint: Checkpoint = self.serde.loads_typed((row.checkpoint_type, row.checkpoint_blob))
        metadata: CheckpointMetadata = self.serde.loads_typed(
            (row.metadata_type, row.metadata_blob)
        )
        writes_stmt = (
            select(GraphWriteRecord)
            .where(
                GraphWriteRecord.thread_id == row.thread_id,
                GraphWriteRecord.checkpoint_ns == row.checkpoint_ns,
                GraphWriteRecord.checkpoint_id == row.checkpoint_id,
            )
            .order_by(GraphWriteRecord.idx.asc())
        )
        pending_writes = [
            (
                w.task_id,
                w.channel,
                self.serde.loads_typed((w.value_type, w.value_blob)),
            )
            for w in session.scalars(writes_stmt).all()
        ]
        cfg: RunnableConfig = {
            "configurable": {
                "thread_id": row.thread_id,
                "checkpoint_ns": row.checkpoint_ns,
                "checkpoint_id": row.checkpoint_id,
            }
        }
        parent_cfg: RunnableConfig | None = (
            {
                "configurable": {
                    "thread_id": row.thread_id,
                    "checkpoint_ns": row.checkpoint_ns,
                    "checkpoint_id": row.parent_checkpoint_id,
                }
            }
            if row.parent_checkpoint_id
            else None
        )
        return CheckpointTuple(
            config=cfg,
            checkpoint=checkpoint,
            metadata=metadata,
            parent_config=parent_cfg,
            pending_writes=pending_writes,
        )

    def get_tuple(self, config: RunnableConfig) -> CheckpointTuple | None:
        configurable = config["configurable"]
        thread_id = str(configurable["thread_id"])
        checkpoint_ns = str(configurable.get("checkpoint_ns", ""))
        checkpoint_id = get_checkpoint_id(config)

        with self._session_factory() as session:
            stmt = select(GraphCheckpointRecord).where(
                GraphCheckpointRecord.thread_id == thread_id,
                GraphCheckpointRecord.checkpoint_ns == checkpoint_ns,
            )
            if checkpoint_id:
                stmt = stmt.where(GraphCheckpointRecord.checkpoint_id == checkpoint_id)
            else:
                stmt = stmt.order_by(GraphCheckpointRecord.checkpoint_id.desc()).limit(1)
            row = session.scalars(stmt).first()
            if row is None:
                return None
            return self._to_tuple(session, row)

    def list(
        self,
        config: RunnableConfig | None,
        *,
        filter: dict[str, Any] | None = None,
        before: RunnableConfig | None = None,
        limit: int | None = None,
    ) -> Iterator[CheckpointTuple]:
        with self._session_factory() as session:
            stmt = select(GraphCheckpointRecord).order_by(
                GraphCheckpointRecord.checkpoint_id.desc()
            )
            if config is not None:
                configurable = config["configurable"]
                stmt = stmt.where(
                    GraphCheckpointRecord.thread_id == str(configurable["thread_id"])
                )
                if "checkpoint_ns" in configurable:
                    stmt = stmt.where(
                        GraphCheckpointRecord.checkpoint_ns == str(configurable["checkpoint_ns"])
                    )
            if before is not None and (before_id := get_checkpoint_id(before)):
                stmt = stmt.where(GraphCheckpointRecord.checkpoint_id < before_id)
            if limit is not None:
                stmt = stmt.limit(limit)
            rows = session.scalars(stmt).all()
            for row in rows:
                yield self._to_tuple(session, row)

    def put(
        self,
        config: RunnableConfig,
        checkpoint: Checkpoint,
        metadata: CheckpointMetadata,
        new_versions: ChannelVersions,
    ) -> RunnableConfig:
        configurable = config["configurable"]
        thread_id = str(configurable["thread_id"])
        checkpoint_ns = str(configurable.get("checkpoint_ns", ""))
        checkpoint_id = str(checkpoint["id"])
        parent_id = configurable.get("checkpoint_id")

        cp_type, cp_blob = self.serde.dumps_typed(checkpoint)
        meta_type, meta_blob = self.serde.dumps_typed(metadata)

        with self._session_factory() as session:
            record = GraphCheckpointRecord(
                thread_id=thread_id,
                checkpoint_ns=checkpoint_ns,
                checkpoint_id=checkpoint_id,
                parent_checkpoint_id=str(parent_id) if parent_id else None,
                checkpoint_type=cp_type,
                checkpoint_blob=cp_blob,
                metadata_type=meta_type,
                metadata_blob=meta_blob,
            )
            session.merge(record)
            session.commit()

        return {
            "configurable": {
                "thread_id": thread_id,
                "checkpoint_ns": checkpoint_ns,
                "checkpoint_id": checkpoint_id,
            }
        }

    def put_writes(
        self,
        config: RunnableConfig,
        writes: Sequence[tuple[str, Any]],
        task_id: str,
        task_path: str = "",
    ) -> None:
        configurable = config["configurable"]
        thread_id = str(configurable["thread_id"])
        checkpoint_ns = str(configurable.get("checkpoint_ns", ""))
        checkpoint_id = str(configurable["checkpoint_id"])

        with self._session_factory() as session:
            for idx, (channel, value) in enumerate(writes):
                val_type, val_blob = self.serde.dumps_typed(value)
                session.merge(
                    GraphWriteRecord(
                        thread_id=thread_id,
                        checkpoint_ns=checkpoint_ns,
                        checkpoint_id=checkpoint_id,
                        task_id=task_id,
                        idx=idx,
                        channel=channel,
                        value_type=val_type,
                        value_blob=val_blob,
                    )
                )
            session.commit()

    def delete_thread(self, thread_id: str) -> None:
        with self._session_factory() as session:
            session.execute(
                delete(GraphWriteRecord).where(GraphWriteRecord.thread_id == thread_id)
            )
            session.execute(
                delete(GraphCheckpointRecord).where(GraphCheckpointRecord.thread_id == thread_id)
            )
            session.commit()
