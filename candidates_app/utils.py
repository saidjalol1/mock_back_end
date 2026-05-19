from google import genai
from decouple import config
from datetime import datetime
import json
import resend
from django.template.loader import render_to_string
from django.utils.html import strip_tags

resend.api_key = config("RESEND_API_KEY", default="")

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

    try:
        correct_answers = json.loads(answer_sheet_json) if isinstance(answer_sheet_json, str) else answer_sheet_json
    except (json.JSONDecodeError, TypeError):
        return score

    try:
        candidate_answers = json.loads(candidate_json or "{}") if isinstance(candidate_json, str) else (candidate_json or {})
    except (json.JSONDecodeError, TypeError):
        candidate_answers = {}

    def normalize_str(s):
        return str(s).strip().lower()

    def parse_to_list(val):
        """Return a list of normalized tokens from a value which may be string or list."""
        if val is None:
            return []
        if isinstance(val, (list, tuple)):
            return [normalize_str(v) for v in val if v is not None and str(v).strip() != ""]
        s = str(val).strip()
        if s == "":
            return []
        # Allow comma or slash separated inputs from legacy formats
        if "," in s:
            return [normalize_str(p) for p in s.split(",") if p.strip() != ""]
        if "/" in s:
            return [normalize_str(p) for p in s.split("/") if p.strip() != ""]
        return [normalize_str(s)]

    def answers_match(candidate_val, correct_val):
        """Robust matching for single, OR and AND (slash) correct formats.

        - Comma in the correct value means multiple accepted options (OR).
        - Slash in an accepted option means both parts required (AND).
        - Candidate answers may be strings or lists; lists are treated as exact selections
          (order-insensitive) when matching AND, and as single-selection when matching OR.
        """
        cand_list = parse_to_list(candidate_val)
        # If correct_val is a list, treat as OR alternatives
        if isinstance(correct_val, (list, tuple)):
            correct_opts = [normalize_str(x) for x in correct_val]
        else:
            correct_opts = [c.strip() for c in str(correct_val).split(",") if c.strip() != ""]

        for opt in correct_opts:
            opt = opt.strip()
            if opt == "":
                continue

            # AND case: both parts required
            if "/" in opt:
                required = set([normalize_str(p) for p in opt.split("/") if p.strip() != ""]) 
                cand_set = set(cand_list)
                if cand_set == required:
                    return True
            else:
                # OR case: candidate must match exactly a single accepted option
                if len(cand_list) == 1 and normalize_str(cand_list[0]) == normalize_str(opt):
                    return True

        return False

    def get_candidate_answer(q_num, candidate_answers):
        q_str = str(q_num)
        # Direct match
        if q_str in candidate_answers:
            return candidate_answers[q_str]

        # Range key: "26-27"
        for key, val in candidate_answers.items():
            if "-" in key:
                try:
                    start, end = map(int, key.split("-"))
                    if start <= int(q_num) <= end:
                        idx = int(q_num) - start
                        if isinstance(val, list) and idx < len(val):
                            return val[idx]
                        elif isinstance(val, str):
                            # e.g. "A/B" or comma-separated stored as string for range
                            if "/" in val:
                                parts = [p.strip() for p in val.split("/")]
                                if idx < len(parts):
                                    return parts[idx]
                            if "," in val:
                                parts = [p.strip() for p in val.split(",")]
                                if idx < len(parts):
                                    return parts[idx]
                except (ValueError, TypeError):
                    pass

        return None

    for q, correct in correct_answers.items():
        try:
            # Skip empty correct answers
            if correct is None or (isinstance(correct, str) and correct.strip() == ""):
                continue

            candidate_val = get_candidate_answer(q, candidate_answers)

            # If no candidate provided, skip
            if candidate_val is None:
                continue

            if answers_match(candidate_val, correct):
                score += 1

        except Exception:
            # Don't let a single problematic question break scoring
            continue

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


def send_section_result_email(candidate, answers):
    """Send auto-graded reading/listening results immediately after submission."""
    html_content = render_to_string("emails/section_result.html", {
        "candidate": candidate,
        "test": candidate.test,
        "reading_score": answers.reading_score,
        "listening_score": answers.listening_score,
    })
    text_content = f"""
Hello {candidate.full_name},

Your section results for {candidate.test.name}:

Reading Band: {answers.reading_score}
Listening Band: {answers.listening_score}

Best regards,
The Wester Team
"""
    try:
        resend.Emails.send({
            "from": "info@trucklink.uz",
            "to": candidate.email,
            "subject": f"Your Section Results — {candidate.test.name}",
            "html": html_content,
            "text": text_content,
        })
    except Exception as e:
        print("Section result email failed:", e)
