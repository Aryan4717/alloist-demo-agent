"""Real AI agent: LLM + tools + Alloist enforcement."""

from dotenv import load_dotenv
load_dotenv()

import os
import json
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from alloist import init, enforce, AlloistPolicyDeniedError

init(api_key=os.environ.get("ALLOIST_TOKEN", ""))

# OpenAI client (pip install openai)
from openai import OpenAI

client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY", ""))


def send_email(to: str, subject: str, body: str) -> str:
    """Actually send an email. Alloist gates this before execution."""
    try:
        enforce(
            action="gmail.send",
            metadata={"to": to, "recipient_count": 1},
        )
    except AlloistPolicyDeniedError as e:
        return f"Blocked by policy: {e}"

    # Real send via SMTP (configure SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS in .env)
    smtp_host = os.environ.get("SMTP_HOST", "smtp.gmail.com")
    smtp_port = int(os.environ.get("SMTP_PORT", "587"))
    smtp_user = os.environ.get("SMTP_USER", "")
    smtp_pass = os.environ.get("SMTP_PASS", "")

    if not smtp_user or not smtp_pass:
        return "Email not sent: SMTP credentials not configured (set SMTP_USER, SMTP_PASS)"

    msg = MIMEMultipart()
    msg["From"] = smtp_user
    msg["To"] = to
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))

    try:
        with smtplib.SMTP(smtp_host, smtp_port) as server:
            server.starttls()
            server.login(smtp_user, smtp_pass)
            server.sendmail(smtp_user, to, msg.as_string())
        return f"Email sent to {to}"
    except Exception as e:
        return f"SMTP error: {e}"


def create_booking(user: str, price: float, description: str) -> str:
    """Create a booking. Alloist gates this (e.g. deny if price > 1000)."""
    try:
        enforce(
            action="booking.create",
            metadata={"price": price, "user": user},
        )
    except AlloistPolicyDeniedError as e:
        return f"Blocked by policy: {e}"

    # Real action: persist to file (or call a real API)
    booking = {"user": user, "price": price, "description": description}
    path = os.path.join(os.path.dirname(__file__), "bookings.jsonl")
    with open(path, "a") as f:
        f.write(json.dumps(booking) + "\n")
    return f"Booking created for {user} at ${price}"


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "send_email",
            "description": "Send an email to a recipient",
            "parameters": {
                "type": "object",
                "properties": {
                    "to": {"type": "string", "description": "Recipient email"},
                    "subject": {"type": "string", "description": "Email subject"},
                    "body": {"type": "string", "description": "Email body"},
                },
                "required": ["to", "subject", "body"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_booking",
            "description": "Create a booking/reservation",
            "parameters": {
                "type": "object",
                "properties": {
                    "user": {"type": "string"},
                    "price": {"type": "number"},
                    "description": {"type": "string"},
                },
                "required": ["user", "price", "description"],
            },
        },
    },
]


def run_agent(user_message: str) -> str:
    """Run the agent: LLM decides which tools to call, we enforce before each."""
    messages = [{"role": "user", "content": user_message}]

    while True:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
        )

        choice = response.choices[0]
        if choice.finish_reason == "stop":
            return choice.message.content or "Done."

        if choice.finish_reason == "tool_calls":
            for tc in choice.message.tool_calls or []:
                name = tc.function.name
                args = json.loads(tc.function.arguments or "{}")

                if name == "send_email":
                    result = send_email(args.get("to", ""), args.get("subject", ""), args.get("body", ""))
                elif name == "create_booking":
                    result = create_booking(
                        args.get("user", ""),
                        args.get("price", 0),
                        args.get("description", ""),
                    )
                else:
                    result = f"Unknown tool: {name}"

                messages.append(choice.message)
                messages.append({
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": result,
                })
        else:
            return choice.message.content or "Done."


if __name__ == "__main__":
    import sys
    prompt = sys.argv[1] if len(sys.argv) > 1 else "Send an email to ka1710650@gmail.com saying hello from Alloist"
    print(run_agent(prompt))