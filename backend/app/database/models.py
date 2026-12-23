from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.database.session import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class UserSession(Base):
    """Local demo user or session record."""

    __tablename__ = "user_sessions"

    id = Column(Integer, primary_key=True, index=True)
    session_token = Column(String(128), unique=True, nullable=False, index=True)
    display_name = Column(String(120), default="Local Researcher", nullable=False)
    preferred_provider = Column(String(32), default="gemini", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


class ResearchPaper(Base):
    """Uploaded research paper metadata and extracted section text."""

    __tablename__ = "research_papers"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(255), nullable=False)
    stored_path = Column(String(512), nullable=False)
    file_size_bytes = Column(Integer, nullable=False)
    page_count = Column(Integer, default=0, nullable=False)
    upload_status = Column(String(40), default="uploaded", nullable=False)
    processing_status = Column(String(40), default="pending", nullable=False)
    status_message = Column(Text, nullable=True)
    is_scanned = Column(Boolean, default=False, nullable=False)

    title = Column(String(512), nullable=True)
    authors = Column(JSON, default=list)
    abstract = Column(Text, nullable=True)
    keywords = Column(JSON, default=list)
    sections = Column(JSON, default=dict)
    section_pages = Column(JSON, default=dict)
    raw_page_texts = Column(JSON, default=list)

    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    analysis = relationship("PaperAnalysis", back_populates="paper", uselist=False, cascade="all, delete-orphan")


class PaperAnalysis(Base):
    """Structured analysis report generated for an uploaded paper."""

    __tablename__ = "paper_analyses"

    id = Column(Integer, primary_key=True, index=True)
    paper_id = Column(Integer, ForeignKey("research_papers.id", ondelete="CASCADE"), unique=True, nullable=False)

    research_objective = Column(Text, nullable=True)
    problem_addressed = Column(Text, nullable=True)
    research_methodology = Column(Text, nullable=True)
    technologies_used = Column(JSON, default=list)
    dataset_used = Column(Text, nullable=True)
    key_findings = Column(JSON, default=list)
    strengths = Column(JSON, default=list)
    limitations = Column(JSON, default=list)
    future_research_directions = Column(JSON, default=list)
    is_demo_mode = Column(Boolean, default=False, nullable=False)

    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    paper = relationship("ResearchPaper", back_populates="analysis")


class ChatConversation(Base):
    """Research chat conversation thread."""

    __tablename__ = "chat_conversations"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), default="New Research Thread", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    messages = relationship("ChatMessage", back_populates="conversation", cascade="all, delete-orphan")


class ChatMessage(Base):
    """Individual user or assistant message with RAG citations."""

    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("chat_conversations.id", ondelete="CASCADE"), nullable=False)
    role = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    citations = Column(JSON, default=list)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    conversation = relationship("ChatConversation", back_populates="messages")


class ResearchGap(Base):
    """Detected potential research gap across one or more papers."""

    __tablename__ = "research_gaps"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    explanation = Column(Text, nullable=False)
    supporting_evidence = Column(Text, nullable=False)
    related_paper_ids = Column(JSON, default=list)
    page_references = Column(JSON, default=list)
    why_it_matters = Column(Text, nullable=False)
    origin_type = Column(String(40), default="inferred", nullable=False)  # explicit | inferred
    confidence_level = Column(String(20), default="medium", nullable=False)  # high | medium | low
    validation_notes = Column(Text, nullable=True)
    is_demo_mode = Column(Boolean, default=False, nullable=False)

    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    solutions = relationship("GeneratedSolution", back_populates="gap", cascade="all, delete-orphan")


class GeneratedSolution(Base):
    """Candidate student-level solution generated for a research gap."""

    __tablename__ = "generated_solutions"

    id = Column(Integer, primary_key=True, index=True)
    gap_id = Column(Integer, ForeignKey("research_gaps.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    how_it_addresses_gap = Column(Text, nullable=False)
    proposed_methodology = Column(Text, nullable=False)
    suggested_algorithms = Column(JSON, default=list)
    technologies_required = Column(JSON, default=list)
    dataset_requirements = Column(Text, nullable=False)
    expected_outcome = Column(Text, nullable=False)
    potential_challenges = Column(JSON, default=list)
    is_demo_mode = Column(Boolean, default=False, nullable=False)

    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    gap = relationship("ResearchGap", back_populates="solutions")
    feasibility = relationship(
        "FeasibilityAssessment",
        back_populates="solution",
        uselist=False,
        cascade="all, delete-orphan",
    )


class FeasibilityAssessment(Base):
    """Deterministic weighted feasibility score and criterion breakdown."""

    __tablename__ = "feasibility_assessments"

    id = Column(Integer, primary_key=True, index=True)
    solution_id = Column(Integer, ForeignKey("generated_solutions.id", ondelete="CASCADE"), unique=True, nullable=False)

    technical_feasibility = Column(Float, nullable=False)
    dataset_availability = Column(Float, nullable=False)
    implementation_time = Column(Float, nullable=False)
    cost_and_resources = Column(Float, nullable=False)
    required_skills = Column(Float, nullable=False)
    expected_impact = Column(Float, nullable=False)

    criterion_explanations = Column(JSON, default=dict)
    strengths = Column(JSON, default=list)
    weaknesses = Column(JSON, default=list)

    final_score = Column(Float, nullable=False)
    category = Column(String(64), nullable=False)
    is_recommended = Column(Boolean, default=False, nullable=False)
    recommendation_reason = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)
    solution = relationship("GeneratedSolution", back_populates="feasibility")


class ProjectProposal(Base):
    """Generated student project proposal derived from a gap and solution."""

    __tablename__ = "project_proposals"

    id = Column(Integer, primary_key=True, index=True)
    gap_id = Column(Integer, ForeignKey("research_gaps.id", ondelete="SET NULL"), nullable=True)
    solution_id = Column(Integer, ForeignKey("generated_solutions.id", ondelete="SET NULL"), nullable=True)

    project_title = Column(String(255), nullable=False)
    abstract = Column(Text, nullable=False)
    problem_statement = Column(Text, nullable=False)
    existing_system = Column(Text, nullable=False)
    existing_limitations = Column(Text, nullable=False)
    proposed_system = Column(Text, nullable=False)
    objectives = Column(JSON, default=list)
    proposed_methodology = Column(Text, nullable=False)
    technology_stack = Column(JSON, default=list)
    expected_outcomes = Column(JSON, default=list)
    implementation_roadmap = Column(JSON, default=list)
    future_scope = Column(Text, nullable=False)
    references = Column(JSON, default=list)
    is_demo_mode = Column(Boolean, default=False, nullable=False)

    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


class ActivityLog(Base):
    """Tracks recent research pipeline events for the dashboard."""

    __tablename__ = "activity_logs"

    id = Column(Integer, primary_key=True, index=True)
    event_type = Column(String(64), nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
