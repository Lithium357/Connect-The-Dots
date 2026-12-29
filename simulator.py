"""Connect the Dots v0.1: deterministic, entirely offline message fixture.

No network, real identity checks, inboxes, tools, agents, or action execution.
Every outbound message is an explicit call by the test harness.
Run the tests: python -m unittest -v
"""
from dataclasses import dataclass, field
from typing import Optional
import json
import re

VERSION = "0.1"
TYPES = {"REQUEST", "RESPONSE", "ACK", "CLOSE"}
FIELDS = {"v", "conversation_id", "message_id", "in_reply_to",
          "type", "payload", "remaining_budget"}
MAX_BUDGET = 16
MAX_BYTES = 4096
MAX_PAYLOAD = 1024
MAX_SEEN = 64
ID = re.compile(r"[A-Za-z0-9_-]{1,64}\Z")


def valid_id(value):
    return isinstance(value, str) and ID.fullmatch(value) is not None


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def decode(raw):
    """Validate a wire envelope; return a dictionary or None."""
    if not isinstance(raw, str):
        return None
    try:
        if len(raw.encode("utf-8")) > MAX_BYTES:
            return None
        data = json.loads(raw, object_pairs_hook=unique_object)
    except (ValueError, UnicodeError, RecursionError):
        return None
    if not isinstance(data, dict) or set(data) != FIELDS:
        return None
    if data["v"] != VERSION:
        return None
    if not valid_id(data["conversation_id"]) or not valid_id(data["message_id"]):
        return None
    kind = data["type"]
    if not isinstance(kind, str) or kind not in TYPES:
        return None
    ref = data["in_reply_to"]
    if kind in {"RESPONSE", "ACK"}:
        if not valid_id(ref):
            return None
    elif ref is not None:
        return None
    payload = data["payload"]
    if not isinstance(payload, str) or len(payload) > MAX_PAYLOAD:
        return None
    budget = data["remaining_budget"]
    if type(budget) is not int or not 0 <= budget <= MAX_BUDGET:
        return None
    return data


@dataclass
class Session:
    """A locally created session with a fictional transport peer."""
    local: str
    peer: str
    conversation_id: str
    deadline: int
    budget: int
    owner_approved: bool
    state: str = field(default="OPEN", init=False)
    peer_remaining_budget: Optional[int] = field(default=None, init=False)
    _sequence: int = field(default=0, init=False)
    seen: set = field(default_factory=set, init=False)
    sent: dict = field(default_factory=dict, init=False)
    pending_local: set = field(default_factory=set, init=False)
    pending_remote: set = field(default_factory=set, init=False)
    seen_application: set = field(default_factory=set, init=False)
    acked_local: set = field(default_factory=set, init=False)
    acked_remote: set = field(default_factory=set, init=False)

    def __post_init__(self):
        if self.owner_approved is not True:
            raise ValueError("local owner approval required")
        if not all(valid_id(x) for x in (self.local, self.peer, self.conversation_id)):
            raise ValueError("invalid fixture identity")
        if self.local == self.peer:
            raise ValueError("local and peer identities must differ")
        if type(self.budget) is not int or not 0 <= self.budget <= MAX_BUDGET:
            raise ValueError("invalid local budget")
        if type(self.deadline) is not int or self.deadline < 0:
            raise ValueError("invalid fixture deadline")

    def tick(self, now):
        if self.state == "OPEN" and now >= self.deadline:
            self.state = "EXPIRED"
        return self.state

    def emit(self, kind, now, *, payload="", in_reply_to=None):
        """Explicit fixture send. Return a serialized envelope or None."""
        if self.tick(now) != "OPEN" or kind not in TYPES:
            return None
        if kind == "RESPONSE" and in_reply_to not in self.pending_remote:
            return None
        if kind == "ACK" and (in_reply_to not in self.seen_application
                              or in_reply_to in self.acked_remote):
            return None
        application = kind in {"REQUEST", "RESPONSE"}
        if application and self.budget == 0:
            return None
        next_budget = self.budget - int(application)
        seq = self._sequence + 1
        message_id = f"{self.local}-{seq}"
        if message_id in self.seen:
            return None
        packet = {
            "v": VERSION, "conversation_id": self.conversation_id,
            "message_id": message_id, "in_reply_to": in_reply_to,
            "type": kind, "payload": payload, "remaining_budget": next_budget,
        }
        raw = json.dumps(packet, ensure_ascii=True, separators=(",", ":"))
        if decode(raw) is None:
            return None
        self._sequence = seq
        self.budget = next_budget
        self.sent[message_id] = kind
        if kind == "REQUEST":
            self.pending_local.add(message_id)
        elif kind == "RESPONSE":
            self.pending_remote.remove(in_reply_to)
        elif kind == "ACK":
            self.acked_remote.add(in_reply_to)
        elif kind == "CLOSE":
            self.state = "CLOSED"
        return raw

    def receive(self, raw, fixture_peer, now):
        """Accept inert data if valid. Never emits a response or executes payload."""
        if fixture_peer != self.peer or self.tick(now) != "OPEN":
            return None
        packet = decode(raw)
        if packet is None or packet["conversation_id"] != self.conversation_id:
            return None
        mid = packet["message_id"]
        if mid in self.seen or mid in self.sent:
            return None
        if len(self.seen) >= MAX_SEEN:
            self.state = "CLOSED"
            return None
        kind, ref = packet["type"], packet["in_reply_to"]
        if kind == "RESPONSE" and ref not in self.pending_local:
            return None
        if kind == "ACK" and (self.sent.get(ref) not in {"REQUEST", "RESPONSE"}
                              or ref in self.acked_local):
            return None
        # The peer reports its own allowance, not ours. Never mutate local
        # send permission as a side effect of receiving a peer packet.
        self.peer_remaining_budget = packet["remaining_budget"]
        self.seen.add(mid)
        if kind in {"REQUEST", "RESPONSE"}:
            self.seen_application.add(mid)
        if kind == "REQUEST":
            self.pending_remote.add(mid)
        elif kind == "RESPONSE":
            self.pending_local.remove(ref)
        elif kind == "ACK":
            self.acked_local.add(ref)
        elif kind == "CLOSE":
            self.state = "CLOSED"
        return packet


@dataclass
class Endpoint:
    """Fixture session registry; closed or expired IDs are never reused."""
    name: str
    sessions: dict = field(default_factory=dict, init=False)

    def open_session(self, peer, conversation_id, deadline, budget, owner_approved):
        if conversation_id in self.sessions:
            raise ValueError("session IDs cannot be reused")
        session = Session(self.name, peer, conversation_id, deadline,
                          budget, owner_approved)
        self.sessions[conversation_id] = session
        return session

    def receive(self, raw, fixture_peer, now):
        data = decode(raw)
        if data is None:
            return None
        session = self.sessions.get(data["conversation_id"])
        if session is None:
            return None
        return session.receive(raw, fixture_peer, now)
