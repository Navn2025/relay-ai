import os
import re

from dotenv import load_dotenv
from twilio.rest import Client
from twilio.base.exceptions import TwilioRestException

load_dotenv()


class PhoneVerifier:

    def __init__(self):

        self.client = Client(
            os.environ["TWILIO_ACCOUNT_SID"],
            os.environ["TWILIO_AUTH_TOKEN"]
        )

        self.service = self.client.verify.v2.services(
            os.environ["TWILIO_VERIFY_SERVICE_SID"]
        )

    def start_verification(self, phone_number: str):

        if not re.fullmatch(
            r"\+[1-9][0-9]{1,14}",
            phone_number
        ):
            raise ValueError("Invalid phone number format")

        verification = self.service.verifications.create(
            to=phone_number,
            channel="sms"
        )

        if verification.status != "pending":
            raise RuntimeError("Verification could not be started")

        return verification.sid

    def verify_code(
        self,
        verification_sid: str,
        phone_number: str,
        code: str
    ):

        if not re.fullmatch(r"[0-9]{6}", code):
            return False

        try:

            result = self.service.verification_checks.create(
                verification_sid=verification_sid,
                code=code
            )

            return (
                result.status == "approved"
                and result.to == phone_number
            )

        except TwilioRestException:

            return False

if __name__ == "__main__":

    from getpass import getpass

    verifier = PhoneVerifier()

    phone = input("Enter your phone number: ").strip()

    verification_sid = verifier.start_verification(phone)

    print("Verification code sent.")

    code = getpass("Enter your Relay OTP: ")

    approved = verifier.verify_code(
        verification_sid,
        phone,
        code
    )

    if approved:
        print("Phone verification successful")
    else:
        print("Phone verification failed")