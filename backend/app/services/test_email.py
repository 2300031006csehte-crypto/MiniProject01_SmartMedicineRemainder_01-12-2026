"""CLI diagnostic & verification script for MediPal Gmail/SMTP email delivery.

Usage (from backend/ directory):
  python -m app.services.test_email --diag
  python -m app.services.test_email --single someone@example.com
  python -m app.services.test_email --recipients user1@gmail.com user2@outlook.com
"""

import argparse
import asyncio
import json

from app.config import get_settings
from app.services.email_service import (
    check_smtp_connection,
    send_bulk_emails,
    send_email,
)

TEST_HTML = """
<html>
  <body style="font-family: Arial, sans-serif; color: #26344A; background: #F8F7FF; padding: 24px;">
    <div style="max-width: 520px; margin: auto; background: #FFFFFF; border-radius: 16px; padding: 24px; border: 1px solid #E5E1F8;">
      <h2 style="margin-top: 0; color: #26344A;">Welcome to MediPal!</h2>
      <p>Your Gmail SMTP integration is working successfully.</p>
      <p>Thank you for testing <strong>MediPal – Smart Medicine Reminder</strong>.</p>
    </div>
  </body>
</html>
"""


async def run_diagnostic() -> bool:
    settings = get_settings()
    print("=== MediPal SMTP Diagnostic (Non-Destructive) ===")
    result = await check_smtp_connection(verify_auth=True, settings=settings)
    print(json.dumps(result, indent=2))
    return bool(result.get("ok"))


async def run_single_test(recipient: str) -> None:
    print(f"Sending single test email to {recipient}...")
    await send_email(
        recipient=recipient,
        subject="MediPal Email Verification Test",
        html_content=TEST_HTML,
    )
    print(f"SUCCESS: Email accepted by SMTP for {recipient}")


async def run_bulk_test(recipients: list[str]) -> None:
    print(f"Sending individual emails to {len(recipients)} recipients...")
    results = await send_bulk_emails(
        recipients=recipients,
        subject="MediPal Email Verification Test",
        html_content=TEST_HTML,
    )
    for item in results:
        prefix = "SUCCESS" if item.success else "FAILED"
        print(f"{prefix}: {item.recipient} -> {item.detail}")


async def main() -> None:
    parser = argparse.ArgumentParser(description="MediPal SMTP Diagnostic & Email Tester")
    parser.add_argument("--diag", action="store_true", help="Run non-destructive SMTP/TLS/auth check")
    parser.add_argument("--single", type=str, help="Send a single test email to the specified address")
    parser.add_argument(
        "--recipients",
        nargs="+",
        help="Send individual test emails to one or more dynamic recipient addresses",
    )
    args = parser.parse_args()

    if args.diag or (not args.single and not args.recipients):
        await run_diagnostic()
        return

    ok = await run_diagnostic()
    if not ok:
        print("Aborting real email send because SMTP diagnostic failed.")
        return

    if args.single:
        await run_single_test(args.single)
    elif args.recipients:
        await run_bulk_test(args.recipients)


if __name__ == "__main__":
    asyncio.run(main())
