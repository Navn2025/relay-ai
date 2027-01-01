from dataclasses import dataclass
from threading import Lock
from time import monotonic


@dataclass
class CallSession:

    phone_number: str
    expires_at: float
    verification_sid: str | None = None
    status: str = "reserved"


class CallSessionStore:

    def __init__(self, ttl_seconds=300):

        self.sessions: dict[str, CallSession] = {}

        self.ttl_seconds = ttl_seconds

        self.lock = Lock()

    def _get_valid_session(self, call_sid):

        session = self.sessions.get(call_sid)

        if session is None:
            return None

        if monotonic() >= session.expires_at:
            return None

        return session

    def reserve(self, call_sid, phone_number):

        with self.lock:

            now = monotonic()

            self.sessions = {
                sid: session
                for sid, session in self.sessions.items()
                if session.expires_at > now
            }

            if call_sid in self.sessions:
                return False

            # Limit overlapping verification sessions
            # for the same phone number during development.
            if any(
                session.phone_number == phone_number
                for session in self.sessions.values()
            ):
                return False

            self.sessions[call_sid] = CallSession(
                phone_number=phone_number,
                expires_at=now + self.ttl_seconds
            )

            return True

    def set_challenge(self, call_sid, verification_sid):

        with self.lock:

            session = self._get_valid_session(call_sid)

            if not session or session.status != "reserved":
                return False

            session.verification_sid = verification_sid
            session.status = "pending"

            return True

    def begin_verification(self, call_sid):

        with self.lock:

            session = self._get_valid_session(call_sid)

            if not session or session.status != "pending":
                return None

            session.status = "checking"

            return (
                session.phone_number,
                session.verification_sid
            )

    def complete_verification(self, call_sid, approved):

        with self.lock:
            session = self._get_valid_session(call_sid)
            if not session or session.status != "checking":
                return False
            session.status = (
                "verified" if approved else "failed"
            )
            return approved

    def consume_verified_session(self, call_sid):

        with self.lock:

            session = self._get_valid_session(call_sid)

            if not session or session.status != "verified":
                return None

            session.status = "consumed"

            return session.phone_number