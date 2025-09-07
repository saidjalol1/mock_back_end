from google import genai
from decouple import config
from datetime import datetime
import json
import resend
from django.template.loader import render_to_string
from django.utils.html import strip_tags

resend.api_key = "re_dohYd8F6_HkNZ8GsqqNRRAnLqnpKQ1sDU"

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
    
    
def calculate_section_score(answer_sheet_json: str, candidate_json: str) -> int:
    score = 0
    if not answer_sheet_json:
        return score

    correct_answers = json.loads(answer_sheet_json)
    candidate_answers = json.loads(candidate_json or "{}")

    for q, correct in correct_answers.items():
        try:
            candidate_ = None
            if q in candidate_answers:
                candidate_ = candidate_answers[q]
            else:
                for group_q, group_ans in candidate_answers.items():
                    if "-" in group_q:
                        start, end = map(int, group_q.split("-"))
                        if int(q) in range(start, end + 1):
                            idx = int(q) - start
                            if isinstance(group_ans, list) and idx < len(group_ans):
                                candidate_ = group_ans[idx]
                                
            if candidate_ is not None:
                correct_opts = [c.strip().lower() for c in str(correct).split(",")]
                cand_value = str(candidate_).strip().lower()

                if cand_value in correct_opts:
                    score += 1

        except Exception:
            pass
    print(score)
    return score



def send_resend_email(candidate, test):
    # Render your HTML template
    html_content = render_to_string("emails/test_assigned.html", {
        "candidate": candidate,
        "test": test,
    })
    text_content = strip_tags(html_content)  # fallback plain text

    try:
        r = resend.Emails.send({
            "from": "info@trucklink.uz",  # or better: verified domain sender (e.g. noreply@trucklink.uz)
            "to": candidate.email,
            "subject": f"You have been assigned to {test.name}",
            "html": html_content,
            "text": text_content,
        })
        return r 
    except Exception as e:
        print("Resend email failed:", e)
        return None
    


def send_resend_test_result(candidate, context):
    html_content = render_to_string("emails/test_result.html", context)
    text_content = f"""
    Hello {candidate.full_name},

    Here are your test results for {candidate.test.name}:

    Reading Score: {context.get('reading')}
    Listening Score: {context.get('listening')}
    Writing: {context.get('writing')}

    Best regards,
    The Wester Team
    """

    try:
        response = resend.Emails.send({
            "from": "info@trucklink.uz",  
            "to": candidate.email,
            "subject": f"Your Test Results - {candidate.test.name}",
            "html": html_content,
            "text": text_content,
        })
        return response
    except Exception as e:
        print("Resend email failed:", e)
        return None