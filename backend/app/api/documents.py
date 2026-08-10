from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..models import User, Document, DocumentChunk
from ..schemas import (
    DocumentOut, DocumentUploadOut, AskDocumentIn, AskDocumentOut,
    SummaryRequestIn, SummaryOut,
)
from ..services.document_service import (
    save_upload, process_document, get_user_document, delete_document,
    ask_document, generate_summary, DocumentError,
)
from ..rag.processor import allowed_file
from .deps import get_current_user

router = APIRouter(prefix="/api/documents", tags=["documents"])


def _doc_out(doc: Document) -> DocumentOut:
    return DocumentOut(
        id=doc.id,
        filename=doc.filename,
        original_name=doc.original_name,
        file_type=doc.file_type,
        size_bytes=doc.size_bytes,
        status=doc.status,
        page_count=doc.page_count,
        summary=doc.summary,
        key_concepts=doc.key_concepts or [],
        error=doc.error,
        subject_id=doc.subject_id,
        topic_id=doc.topic_id,
        created_at=doc.created_at,
    )


@router.get("", response_model=list[DocumentOut])
def list_documents_endpoint(db: Session = Depends(get_db),
                            user: User = Depends(get_current_user)):
    docs = db.query(Document).filter(Document.user_id == user.id).order_by(Document.created_at.desc()).all()
    return [_doc_out(d) for d in docs]


@router.post("/upload", response_model=DocumentUploadOut, status_code=201)
def upload_document_endpoint(
    file: UploadFile = File(...),
    subject_id: int = Form(0),
    topic_id: int = Form(0),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not allowed_file(file.filename or ""):
        raise HTTPException(status_code=400, detail="Unsupported file type. Allowed: .pdf, .txt, .docx")
    content = file.file.read()
    try:
        doc, path = save_upload(user, file.filename, content)
    except DocumentError as e:
        raise HTTPException(status_code=400, detail=str(e))
    db.add(doc)
    db.commit()
    db.refresh(doc)

    try:
        process_document(
            db, user, doc, path,
            subject_id=subject_id or None,
            topic_id=topic_id or None,
        )
    except DocumentError as e:
        db.refresh(doc)
        return DocumentUploadOut(id=doc.id, status=doc.status, filename=doc.original_name)

    return DocumentUploadOut(id=doc.id, status=doc.status, filename=doc.original_name)


@router.get("/{document_id}", response_model=DocumentOut)
def get_document_endpoint(document_id: int, db: Session = Depends(get_db),
                          user: User = Depends(get_current_user)):
    doc = get_user_document(db, user, document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return _doc_out(doc)


@router.delete("/{document_id}", status_code=204)
def delete_document_endpoint(document_id: int, db: Session = Depends(get_db),
                             user: User = Depends(get_current_user)):
    try:
        delete_document(db, user, document_id)
    except DocumentError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/{document_id}/ask", response_model=AskDocumentOut)
def ask_document_endpoint(document_id: int, data: AskDocumentIn, db: Session = Depends(get_db),
                          user: User = Depends(get_current_user)):
    doc = get_user_document(db, user, document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    if doc.status != "ready":
        raise HTTPException(status_code=400, detail="Document is not ready yet")
    try:
        answer, sources = ask_document(db, user, doc, data.question)
    except Exception as e:
        raise HTTPException(status_code=500, detail="Failed to answer: " + str(e))
    return AskDocumentOut(answer=answer, sources=sources)


@router.post("/{document_id}/summary", response_model=SummaryOut)
def summary_document_endpoint(document_id: int, data: SummaryRequestIn, db: Session = Depends(get_db),
                              user: User = Depends(get_current_user)):
    doc = get_user_document(db, user, document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    try:
        result = generate_summary(db, user, doc, data.style)
    except DocumentError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return SummaryOut(document_id=doc.id, summary=result["summary"], key_concepts=result["key_concepts"])
