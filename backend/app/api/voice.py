from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..models import User
from ..schemas import VoiceTranscribeIn, VoiceSpeakIn, VoiceStatusOut
from ..speech.voice import transcribe, speak, status, VoiceError
from .deps import get_current_user

router = APIRouter(prefix="/api/voice", tags=["voice"])


@router.post("/transcribe")
def transcribe_endpoint(data: VoiceTranscribeIn, db: Session = Depends(get_db),
                        user: User = Depends(get_current_user)):
    try:
        text = transcribe(data.audio_base64)
    except VoiceError as e:
        raise HTTPException(status_code=502, detail=str(e))
    return {"text": text}


@router.post("/speak")
def speak_endpoint(data: VoiceSpeakIn, db: Session = Depends(get_db),
                   user: User = Depends(get_current_user)):
    audio = speak(data.text)
    if audio is None:
        raise HTTPException(status_code=501, detail="TTS not available")
    return {"audio_base64": __import__("base64").b64encode(audio).decode()}


@router.get("/status", response_model=VoiceStatusOut)
def status_endpoint(db: Session = Depends(get_db),
                    user: User = Depends(get_current_user)):
    return status()
