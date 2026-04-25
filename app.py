import os

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

from services.ai_service import OpenAIStandupFormatter
from services.standup_store import SupabaseStandupStore

load_dotenv(override=True, verbose=True)

def get_required_env(name):
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


app = Flask(__name__)
formatter = OpenAIStandupFormatter(
    api_key=get_required_env("OPENAI_API_KEY"),
    model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
)
store = SupabaseStandupStore(
    url=get_required_env("SUPABASE_URL"),
    key=get_required_env("SUPABASE_KEY"),
    table_name=os.getenv("SUPABASE_TABLE", "standups"),
)


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/standups")
def list_standups():
    try:
        return jsonify(store.list_standups())
    except Exception as error:
        print(f"[Error] Failed to load standups: {error}")
        return jsonify({"error": "Failed to load standup history from Supabase."}), 500


@app.post("/api/standups")
def create_standup():
    try:
        payload = request.get_json(force=True)
        update = {
            "did": (payload.get("did") or "").strip(),
            "will_do": (payload.get("will_do") or "").strip(),
            "blockers": (payload.get("blockers") or "").strip(),
        }
        if not update["did"] or not update["will_do"]:
            return jsonify({"error": "Fields 'did' and 'will_do' are required."}), 400

        print(f"[API] Input received: {update}")
        formatted_update = formatter.format_update(update)
        saved_item = store.save_standup(update, formatted_update)
        return jsonify(saved_item), 201
    except RuntimeError as error:
        app.logger.exception("[Error] Configuration issue")
        return jsonify({"error": str(error)}), 500
    except Exception as error:
        app.logger.exception("[Error] Failed to create standup")
        return (
            jsonify({"error": f"Failed to format and save standup update: {error}"}),
            500,
        )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True, use_reloader=False)
