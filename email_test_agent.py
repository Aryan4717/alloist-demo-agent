# from alloist import init, enforce, AlloistPolicyDeniedError

# init(api_key="YOUR_CAPABILITY_TOKEN")

# try:
#     enforce(action="gmail.send", metadata={"to": "user@gmail.com"})
#     # Action allowed - proceed with sending email
# except AlloistPolicyDeniedError:
#     # Action blocked by policy
#     print("Cannot send email - policy denied")


from dotenv import load_dotenv

load_dotenv()

import os
from alloist import init, enforce, AlloistPolicyDeniedError

init(api_key=os.environ.get("ALLOIST_TOKEN", ""))


def send_email(to: str) -> None:
    try:
        enforce(
            action="gmail.send",
            metadata={
                "to": to,
                "recipient_count": 1,
            },
        )
        print("✅ Email sent to", to)
    except AlloistPolicyDeniedError as e:
        print("❌ Action blocked:", e)


if __name__ == "__main__":
    send_email("ak1710650@gmail.com")
