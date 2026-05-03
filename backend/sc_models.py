"""
Supreme Court Case Models for LexAssist
Stores structured metadata from the AWS S3 Indian Supreme Court Judgments dataset.
"""
from sqlalchemy import Column, Integer, String, DateTime, Text, Index
from models import Base
import datetime


class SupremeCourtCase(Base):
    """
    Stores parsed Supreme Court case metadata from the AWS S3 public dataset.
    Source: s3://indian-supreme-court-judgments/metadata/parquet/
    """
    __tablename__ = "supreme_court_cases"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(String, unique=True, index=True)       # Unique case identifier from dataset
    cnr = Column(String, nullable=True, index=True)         # Case Number Record
    title = Column(String, index=True)                       # Full case title
    petitioner = Column(String, nullable=True, index=True)   # Petitioner name
    respondent = Column(String, nullable=True, index=True)   # Respondent name
    court = Column(String, default="Supreme Court of India") # Court name
    judges = Column(Text, nullable=True)                     # Judge names (comma separated)
    author_judge = Column(String, nullable=True, index=True) # Author judge
    citation = Column(String, nullable=True, index=True)     # Legal citation
    decision_date = Column(String, nullable=True, index=True)# Decision date as string
    disposal_nature = Column(String, nullable=True)          # How case was disposed
    case_type = Column(String, nullable=True, index=True)    # Type of case
    description = Column(Text, nullable=True)                # Case description/summary
    acts = Column(Text, nullable=True)                       # Acts referenced (extracted)
    sections = Column(Text, nullable=True)                   # Sections referenced (extracted)
    year = Column(Integer, nullable=True, index=True)        # Year of judgment
    source_path = Column(String, nullable=True)              # Path in S3 bucket
    ingested_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))

    # Composite indexes for common query patterns
    __table_args__ = (
        Index('ix_sc_section_act', 'sections', 'acts'),
        Index('ix_sc_year_court', 'year', 'court'),
    )


class IngestionLog(Base):
    """
    Tracks which years have been ingested and their status.
    """
    __tablename__ = "ingestion_logs"

    id = Column(Integer, primary_key=True, index=True)
    year = Column(Integer, unique=True, index=True)
    cases_ingested = Column(Integer, default=0)
    status = Column(String, default="pending")  # pending, in_progress, completed, failed
    error_message = Column(Text, nullable=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
