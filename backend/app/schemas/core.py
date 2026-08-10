from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel


class DocumentOut(BaseModel):
    id: int
    filename: str
    original_name: str
    file_type: str
    size_bytes: int
    status: str
    page_count: int
    summary: str
    key_concepts: List[str]
    error: str
    subject_id: Optional[int] = None
    topic_id: Optional[int] = None
    subject_name: Optional[str] = None
    topic_name: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class DocumentUploadOut(BaseModel):
    id: int
    status: str
    filename: str


class AskDocumentIn(BaseModel):
    question: str
    topic_id: Optional[int] = None


class SourceRef(BaseModel):
    document_id: int
    filename: str
    page_number: int
    snippet: str


class AskDocumentOut(BaseModel):
    answer: str
    sources: List[SourceRef] = []


class SummaryRequestIn(BaseModel):
    style: str = "quick"  # quick | detailed | key_concepts | definitions | formulas | exam_notes


class SummaryOut(BaseModel):
    document_id: int
    summary: str
    key_concepts: List[str] = []


class ConversationOut(BaseModel):
    id: int
    title: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class MessageOut(BaseModel):
    id: int
    role: str
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ConversationDetailOut(ConversationOut):
    messages: List[MessageOut] = []


class TutorChatIn(BaseModel):
    conversation_id: Optional[int] = None
    message: str
    subject_id: Optional[int] = None
    mode: Optional[str] = None  # normal|simple|detailed|examples|analogies|steps|summary|quiz|hint|mistake|revision


class TutorChatOut(BaseModel):
    conversation_id: int
    message_id: int
    reply: str
    sources: List[SourceRef] = []
