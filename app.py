import os
import requests
from flask import Flask, request

app = Flask(__name__)

# এই তিনটা মান Environment Variable হিসেবে সেট করবেন
VERIFY_TOKEN = os.environ.get("VERIFY_TOKEN", "my_secret_verify_token")
PAGE_ACCESS_TOKEN = os.environ.get("PAGE_ACCESS_TOKEN", "")
PAGE_ID = os.environ.get("PAGE_ID", "")

GRAPH_URL = "https://graph.facebook.com/v21.0"

# কিওয়ার্ড অনুযায়ী রিপ্লাই (আপনার মতো বদলে নিন)
KEYWORD_REPLIES = {
    "price": "দাম জানতে আমাদের ইনবক্সে মেসেজ করুন 😊",
    "দাম": "দাম জানতে আমাদের ইনবক্সে মেসেজ করুন 😊",
    "details": "বিস্তারিত জানতে ইনবক্সে মেসেজ দিন।",
}
DEFAULT_REPLY = "আপনার কমেন্টের জন্য ধন্যবাদ! 😊"


def pick_reply(text):
    text = (text or "").lower()
    for keyword, reply in KEYWORD_REPLIES.items():
        if keyword in text:
            return reply
    return DEFAULT_REPLY


def reply_to_comment(comment_id, message):
    url = f"{GRAPH_URL}/{comment_id}/comments"
    resp = requests.post(
        url,
        data={"message": message, "access_token": PAGE_ACCESS_TOKEN},
        timeout=10,
    )
    print("Reply status:", resp.status_code, resp.text)


@app.route("/webhook", methods=["GET"])
def verify():
    # Facebook প্রথমবার webhook যাচাই করার সময় এটা কল করে
    if (
        request.args.get("hub.mode") == "subscribe"
        and request.args.get("hub.verify_token") == VERIFY_TOKEN
    ):
        return request.args.get("hub.challenge", ""), 200
    return "Verification failed", 403


@app.route("/webhook", methods=["POST"])
def receive():
    data = request.get_json(silent=True) or {}

    for entry in data.get("entry", []):
        for change in entry.get("changes", []):
            if change.get("field") != "feed":
                continue
            value = change.get("value", {})

            # শুধু নতুন কমেন্টে রিপ্লাই দেবে
            if value.get("item") != "comment" or value.get("verb") != "add":
                continue

            # পেজ নিজের কমেন্টে রিপ্লাই দিলে লুপ হবে, তাই বাদ
            sender_id = value.get("from", {}).get("id")
            if sender_id == PAGE_ID:
                continue

            comment_id = value.get("comment_id")
            message = value.get("message", "")
            if comment_id:
                reply_to_comment(comment_id, pick_reply(message))

    return "OK", 200


@app.route("/")
def home():
    return "Bot is running", 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
