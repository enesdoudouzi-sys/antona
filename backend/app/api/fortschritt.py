from fastapi import APIRouter, Depends

from app.auth import get_current_user
from app.models.aufgabe import FortschrittEintrag
from app.services import supabase

router = APIRouter(tags=["Fortschritt"])


@router.post("/")
def fortschritt_speichern(
    eintrag: FortschrittEintrag,
    user_id: str = Depends(get_current_user),
):
    supabase.save_progress(
        user_id,
        eintrag.profil_name,
        {
            "theme": eintrag.thema.value,
            "correct": eintrag.richtig,
            "points": eintrag.punkte,
            "difficulty": eintrag.schwierigkeit.value,
        },
    )
    return {"status": "gespeichert"}


@router.get("/{profil_name}")
def fortschritt_laden(
    profil_name: str,
    user_id: str = Depends(get_current_user),
):
    gespeicherte_eintraege = supabase.load_progress(user_id, profil_name)
    gesamt_punkte = sum(e["points"] for e in gespeicherte_eintraege)
    richtig = sum(1 for e in gespeicherte_eintraege if e["correct"])
    eintraege = [
        {
            "profil_name": e["profile_name"],
            "thema": e["theme"],
            "richtig": e["correct"],
            "punkte": e["points"],
            "schwierigkeit": e["difficulty"],
        }
        for e in gespeicherte_eintraege
    ]
    return {
        "profil": profil_name,
        "gesamt_aufgaben": len(eintraege),
        "richtig": richtig,
        "gesamt_punkte": gesamt_punkte,
        "eintraege": eintraege,
    }
