import os
import httpx
import json
import re
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL")
GROQ_URL = os.getenv("GROQ_URL")

headers = {
    "Authorization": f"Bearer {GROQ_API_KEY}",
    "Content-Type": "application/json"
}

async def generate_questions_from_topic(topic: str, difficulty: str, company: str):
    system_prompt = (
        "You are an expert interviewer. Generate ONLY a valid JSON array of 5 interview questions. "
        "Each question should include: title, body, difficulty, tags, company."
    )
    user_prompt = (
        f"Generate 5 {difficulty} interview questions for {company} focused on: {topic}. "
        "Strictly return ONLY a raw JSON list (no explanation)."
    )

    body = {
        "model": GROQ_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "temperature": 0.7
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        res = await client.post(GROQ_URL, headers=headers, json=body)
        res.raise_for_status()
        raw_output = res.json()["choices"][0]["message"]["content"]

        match = re.search(r"\[\s*{.*}\s*\]", raw_output, re.DOTALL)
        if not match:
            raise ValueError("Model did not return valid JSON")

        questions = json.loads(match.group(0))

        for q in questions:
            if isinstance(q.get("tags"), list):
                q["tags"] = ", ".join(q["tags"])

        return questions


async def get_feedback_on_answer(question: str, answer: str) -> dict:
    system_prompt = (
        "You are an expert technical interviewer. You will receive a question and a candidate's answer. "
        "Your job is to provide a JSON response with four fields: strengths, weaknesses, suggestions, and better_answer. "
        "Respond strictly in valid JSON format only."
    )

    user_prompt = f"Question: {question}\nAnswer: {answer}\nNow provide structured feedback."

    body = {
        "model": GROQ_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "temperature": 0.7
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        res = await client.post(GROQ_URL, headers=headers, json=body)
        res.raise_for_status()
        raw_output = res.json()["choices"][0]["message"]["content"]

        match = re.search(r"{.*}", raw_output, re.DOTALL)
        if not match:
            raise ValueError("Model did not return valid JSON")

        return json.loads(match.group(0))
