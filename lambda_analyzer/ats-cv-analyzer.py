import json
import os
import re
import boto3

dynamodb = boto3.resource("dynamodb")
comprehend = boto3.client("comprehend")
translate = boto3.client("translate")

TABLE_NAME = os.environ["TABLE_NAME"]
table = dynamodb.Table(TABLE_NAME)

SHORT_TECH_SKILLS = {"ai", "ml", "bi", "go", "c#", "r", "js", "ui", "ux", "ci", "cd", "qa"}

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "are", "was", "were",
    "will", "have", "has", "had", "not", "but", "your", "our", "their", "into",
    "using", "such", "more", "most", "some", "other", "also", "very", "well",
    "about", "through", "between", "across", "within", "during", "including",
    "based", "related", "working", "work", "use", "used", "make", "help",
    "strong", "good", "plus", "added", "advanced", "advantage", "clear",
    "hands", "hands-on", "experience", "knowledge", "understanding", "familiarity",
    "tasks", "responsibilities", "requirements", "qualifications", "preferred",
    "required", "ability", "skills", "skill", "team", "teams", "junior", "senior",
    "engineer", "analyst", "developer", "specialist", "role", "job", "position",
    "design", "maintain", "build", "deploy", "manage", "write", "implement",
    "monitor", "enforce", "develop", "create", "analyze", "collect", "clean",
    "collaborate", "improve", "support", "joining", "business", "company",
    "core", "fundamentals", "principles", "basics", "concepts", "administration",
    "infrastructure", "automation", "backend", "frontend", "system", "systems",
    "performance", "indicators", "insights", "intelligence", "trends", "reports",
    "reporting", "dashboards", "interactive", "periodic", "regular", "scripts",
    "pipelines", "scalable", "virtual", "networks", "networking", "services",
    "service", "applications", "application", "security", "least-privilege",
    "groups", "subnets", "tools", "tool", "methods", "models", "model",
    "relational", "databases", "database", "engineering", "marketing", "sales",
    "data", "information", "analytics", "solutions", "projects", "project",
    "time", "high", "accuracy", "years", "year", "degree", "field",
    "key", "forecast",
}

def ensure_english(text):
    if not text or not text.strip():
        return text
    lang_resp = comprehend.detect_dominant_language(Text=text[:500])
    languages = lang_resp.get("Languages", [])
    if not languages:
        return text
    dominant_lang = languages[0]["LanguageCode"]
    if dominant_lang != "en":
        trans_resp = translate.translate_text(
            Text=text[:4500],
            SourceLanguageCode=dominant_lang,
            TargetLanguageCode="en"
        )
        return trans_resp["TranslatedText"]
    return text

def extract_keywords_from_comprehend(text):
    truncated_text = text[:4500]
    response = comprehend.detect_key_phrases(
        Text=truncated_text,
        LanguageCode="en"
    )
    keywords = set()
    for phrase in response["KeyPhrases"]:
        if phrase["Score"] < 0.80:
            continue
        words = re.findall(r"[a-zA-Z0-9+#/.-]+", phrase["Text"].lower())
        for w in words:
            w = w.strip(".,-:/")
            if w in STOPWORDS:
                continue
            if len(w) >= 3 or w in SHORT_TECH_SKILLS:
                keywords.add(w)
    return keywords

def lambda_handler(event, context):
    try:
        body = event.get("body", "{}")
        if isinstance(body, str):
            body = json.loads(body)

        cv_id = body.get("cv_id")
        job_description = body.get("job_description", "")

        if not cv_id or not job_description:
            return _response(400, {"error": "cv_id and job_description are required"})

        cv_item = table.get_item(Key={"cv_id": cv_id}).get("Item")
        if not cv_item:
            return _response(404, {"error": "CV not found"})

        cv_text = " ".join([
            cv_item.get("summary", ""),
            cv_item.get("skills", ""),
            cv_item.get("experience", ""),
            cv_item.get("education", ""),
        ])

        jd_en = ensure_english(job_description)
        cv_en = ensure_english(cv_text)

        jd_kw = extract_keywords_from_comprehend(jd_en)

        cv_tokens = set()
        for t in re.findall(r"[a-zA-Z0-9+#/.-]+", cv_en.lower()):
            t = t.strip(".,-:/")
            if t:
                cv_tokens.add(t)
                for part in t.split("-"):
                    if part:
                        cv_tokens.add(part)

        matched = jd_kw & cv_tokens
        missing = jd_kw - cv_tokens

        score = round(len(matched) / len(jd_kw) * 100) if jd_kw else 0
        top_missing = sorted(missing)[:15]

        if score >= 75:
            suggestion = "Strong match! Your CV aligns well with this job."
        elif score >= 50:
            suggestion = "Moderate match. Add the missing keywords if you have relevant experience."
        else:
            suggestion = "Weak match. Review the job description and tailor your CV accordingly."

        table.update_item(
            Key={"cv_id": cv_id},
            UpdateExpression="SET last_match_score = :s",
            ExpressionAttributeValues={":s": score},
        )

        return _response(200, {
            "match_score": score,
            "missing_keywords": top_missing,
            "matched_keywords_count": len(matched),
            "total_jd_keywords": len(jd_kw),
            "suggestions": suggestion,
        })

    except Exception as e:
        return _response(500, {"error": str(e)})

def _response(code, body):
    return {
        "statusCode": code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*"
        },
        "body": json.dumps(body, ensure_ascii=False),
    }