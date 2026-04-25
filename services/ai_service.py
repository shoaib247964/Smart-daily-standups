import json

from openai import OpenAI


class OpenAIStandupFormatter:
    def __init__(self, api_key, model):
        self.client = OpenAI(api_key=api_key)
        self.model = model

    def format_update(self, update):
        print("[AI] Calling OpenAI to format standup update")
        completion = self.client.chat.completions.create(
            model=self.model,
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You turn rough daily standup notes into clean JSON. "
                        "Return only valid JSON with keys: did, will_do, blockers, summary. "
                        "Keep it concise, professional, and faithful to the input."
                    ),
                },
                {
                    "role": "user",
                    "content": json.dumps(update),
                },
            ],
        )
        content = completion.choices[0].message.content
        formatted = json.loads(content)
        print("[AI] Response parsed successfully")
        return {
            "did": formatted.get("did", "").strip(),
            "will_do": formatted.get("will_do", "").strip(),
            "blockers": formatted.get("blockers", "").strip() or "None reported",
            "summary": formatted.get("summary", "").strip(),
        }
