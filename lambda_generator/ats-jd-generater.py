import json
import os
import uuid
import html
import boto3
from datetime import datetime

s3 = boto3.client("s3")
dynamodb = boto3.resource("dynamodb")
translate = boto3.client("translate")

BUCKET_NAME = os.environ["BUCKET_NAME"]
TABLE_NAME  = os.environ["TABLE_NAME"]
table = dynamodb.Table(TABLE_NAME)

HEADERS = {
    "en": {
        "summary":    "PROFESSIONAL SUMMARY",
        "skills":     "SKILLS",
        "experience": "EXPERIENCE",
        "education":  "EDUCATION",
    },
    "ar": {
        "summary":    "الملخص المهني",
        "skills":     "المهارات التقنية",
        "experience": "الخبرات العملية",
        "education":  "التعليم",
    },
}

ARABIC_FIXES = {
    "مثيلين من EC2": "خادمين (Instances) من EC2",
    "مثيلات EC2": "خوادم (Instances) EC2",
    "مثيل EC2": "خادم (Instance) EC2",
    "البنى الخالية من الخوادم": "معمارية Serverless",
    "بدون خادم هجين": "هجين (Hybrid-Serverless)",
    "مولد سيرة ذاتية ATS بدون خادم هجين": "مولد سيرة ذاتية متوافق مع ATS بمعمارية هجينة (Hybrid-Serverless)",
    "تركيز طالب علوم الكمبيوتر": "طالب علوم حاسب متخصص في",
    "ركز طالب علوم الكمبيوتر على": "طالب علوم حاسب متخصص في",
    "علوم الكمبيوتر": "علوم الحاسب",
    "موازن تحميل التطبيقات": "موازن الأحمال (ALB)",
    "بوابة API": "API Gateway",
    "وظائف Lambda": "دوال AWS Lambda",
    "القابلة للتطوير": "القابلة للتوسع (Scalable)",
    "واجهات برمجة تطبيقات REST": "واجهات برمجة التطبيقات (REST APIs)",
}

def fix_arabic_translation(text):
    for wrong, right in ARABIC_FIXES.items():
        text = text.replace(wrong, right)
    return text

def translate_text(text, target_lang):
    if not text or not text.strip():
        return text
    resp = translate.translate_text(
        Text=text[:4500],
        SourceLanguageCode="auto",
        TargetLanguageCode=target_lang
    )
    result = resp["TranslatedText"]
    if target_lang == "ar":
        result = fix_arabic_translation(result)
    return result

def build_cv_html(data, lang="en"):
    h = HEADERS.get(lang, HEADERS["en"])
    direction = "rtl" if lang == "ar" else "ltr"
    align = "right" if lang == "ar" else "left"

    name = html.escape(data["full_name"].upper() if lang == "en" else data["full_name"])
    contact = html.escape(f'{data["email"]}  |  {data["phone"]}')
    summary = html.escape(data["summary"]).replace("\n", "<br>")
    skills = html.escape(data["skills"]).replace("\n", "<br>")
    experience = html.escape(data["experience"]).replace("\n", "<br>")
    education = html.escape(data["education"]).replace("\n", "<br>")

    return f"""<!DOCTYPE html>
<html lang="{lang}" dir="{direction}">
<head>
  <meta charset="UTF-8">
  <title>{name} - CV</title>
  <style>
    body {{
      font-family: "Segoe UI", Tahoma, Arial, sans-serif;
      max-width: 800px;
      margin: 40px auto;
      padding: 0 24px;
      line-height: 1.7;
      color: #111827;
      direction: {direction};
      text-align: {align};
    }}
    h1 {{ margin-bottom: 4px; font-size: 28px; color: #0f172a; }}
    .contact {{ color: #475569; margin-bottom: 24px; direction: ltr; text-align: {align}; }}
    h2 {{
      font-size: 16px;
      color: #0284c7;
      border-bottom: 2px solid #e2e8f0;
      padding-bottom: 4px;
      margin-top: 24px;
    }}
    .skills {{ direction: ltr; text-align: {align}; unicode-bidi: isolate; }}
  </style>
</head>
<body>
  <h1>{name}</h1>
  <div class="contact">{contact}</div>

  <h2>{h["summary"]}</h2>
  <p>{summary}</p>

  <h2>{h["skills"]}</h2>
  <p class="skills">{skills}</p>

  <h2>{h["experience"]}</h2>
  <p>{experience}</p>

  <h2>{h["education"]}</h2>
  <p>{education}</p>
</body>
</html>"""

def lambda_handler(event, context):
    try:
        body = event.get("body", "{}")
        if isinstance(body, str):
            body = json.loads(body)

        required_fields = ["full_name", "email", "phone", "summary", "skills", "experience", "education"]
        missing = [f for f in required_fields if not body.get(f)]
        if missing:
            return _response(400, {"error": "Missing fields: " + ", ".join(missing)})

        lang = body.get("language", "en")
        if lang not in ("en", "ar"):
            lang = "en"

        if lang == "en":
            fields_to_translate = ["full_name", "summary", "skills", "experience", "education"]
        else:
            fields_to_translate = ["full_name", "summary", "experience", "education"]

        translated_data = dict(body)
        for field in fields_to_translate:
            translated_data[field] = translate_text(body[field], lang)

        cv_id   = str(uuid.uuid4())
        s3_key  = f"cvs/{cv_id}.html"
        cv_html = build_cv_html(translated_data, lang)

        s3.put_object(
            Bucket=BUCKET_NAME,
            Key=s3_key,
            Body=cv_html.encode("utf-8"),
            ContentType="text/html; charset=utf-8",
        )

        download_url = s3.generate_presigned_url(
            "get_object",
            Params={
                "Bucket": BUCKET_NAME,
                "Key": s3_key,
                "ResponseContentDisposition": f'attachment; filename="cv-{cv_id[:8]}.html"',
            },
            ExpiresIn=3600,
        )

        table.put_item(Item={
            "cv_id":      cv_id,
            "full_name":  translated_data["full_name"],
            "email":      body["email"],
            "summary":    translated_data["summary"],
            "skills":     translated_data["skills"],
            "experience": translated_data["experience"],
            "education":  translated_data["education"],
            "language":   lang,
            "s3_key":     s3_key,
            "created_at": datetime.utcnow().isoformat(),
        })

        return _response(200, {
            "cv_id":        cv_id,
            "language":     lang,
            "download_url": download_url,
            "message":      "CV generated successfully",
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