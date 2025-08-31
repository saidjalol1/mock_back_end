from google import genai
from decouple import config
from datetime import datetime


def mark_task_2(task_, writing_):
    current_year = datetime.now().year
    client = genai.Client(api_key=config("GEMINI_API"))
    response = client.models.generate_content(
        model="gemini-2.5-flash", contents=f"Mark that academic writing task 2 according to the scoring system in {current_year} topic: {task_} and my writing: {writing_} , return only score of my writing task"
    )
    print(response.text)

def convert_to_band_score_reading(raw_score: int) -> float:
    """
    Convert IELTS Listening raw score (0–40) into Band Score.
    Reference: IELTS official conversion tables.
    """

    if raw_score >= 39:
        return 9.0
    elif raw_score >= 37:
        return 8.5
    elif raw_score >= 35:
        return 8.0
    elif raw_score >= 32:
        return 7.5
    elif raw_score >= 30:
        return 7.0
    elif raw_score >= 26:
        return 6.5
    elif raw_score >= 23:
        return 6.0
    elif raw_score >= 18:
        return 5.5
    elif raw_score >= 16:
        return 5.0
    elif raw_score >= 13:
        return 4.5
    elif raw_score >= 10:
        return 4.0
    elif raw_score >= 7:
        return 3.5
    elif raw_score >= 5:
        return 3.0
    elif raw_score >= 3:
        return 2.5
    else:
        return 2.0


def listening_raw_to_band(raw_score: int) -> float:
    """
    Convert IELTS Listening raw score (0–40) into Band Score.
    Based on official IELTS conversion table.
    """

    if raw_score >= 39:
        return 9.0
    elif raw_score >= 37:
        return 8.5
    elif raw_score >= 35:
        return 8.0
    elif raw_score >= 32:
        return 7.5
    elif raw_score >= 30:
        return 7.0
    elif raw_score >= 26:
        return 6.5
    elif raw_score >= 23:
        return 6.0
    elif raw_score >= 18:
        return 5.5
    elif raw_score >= 16:
        return 5.0
    elif raw_score >= 13:
        return 4.5
    elif raw_score >= 11:
        return 4.0
    else:
        return 3.5
    
    
