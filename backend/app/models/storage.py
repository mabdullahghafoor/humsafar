"""F-26: a durable copy of every stored file (voice, records, clips, reports), so a redeploy cannot lose them."""

from sqlalchemy import BigInteger, Column, DateTime, LargeBinary, String, func

from app.core.database import Base


class StoredFile(Base):
    __tablename__ = "stored_files"

    kind = Column(String(20), primary_key=True)  # voice | records | clips | reports
    file_key = Column(String(120), primary_key=True)  # the same random key the feature keeps in file_url
    data = Column(LargeBinary, nullable=False)  # already encrypted by the caller (voice audio is kept as before)
    size_bytes = Column(BigInteger, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
