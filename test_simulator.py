"""Offline unit fixtures; no real endpoints or integrations."""
import json
import unittest
from simulator import Endpoint, Session, decode, MAX_BYTES


def pair(budget=4, deadline=10):
    return (Session("alpha", "beta", "fixture", deadline, budget, True),
            Session("beta", "alpha", "fixture", deadline, budget, True))


def change(raw, **patch):
    packet = json.loads(raw)
    packet.update(patch)
    return json.dumps(packet)


class ProtocolTests(unittest.TestCase):
    def test_normal_exchange(self):
        a, b = pair()
        req = a.emit("REQUEST", 1, payload="hello")
        packet = b.receive(req, "alpha", 1)
        mid = packet["message_id"]
        ack = b.emit("ACK", 2, in_reply_to=mid)
        self.assertEqual(a.receive(ack, "beta", 2)["type"], "ACK")
        self.assertIsNone(a.emit("ACK", 2, in_reply_to=decode(ack)["message_id"]))
        response = b.emit("RESPONSE", 2, in_reply_to=mid, payload="world")
        self.assertEqual(a.receive(response, "beta", 2)["payload"], "world")
        self.assertFalse(a.pending_local)
        self.assertEqual(len(a.sent), 1)
        self.assertEqual(len(b.sent), 2)

    def test_duplicate_does_not_create_output(self):
        a, b = pair()
        packet = a.emit("REQUEST", 1)
        self.assertIsNotNone(b.receive(packet, "alpha", 1))
        budget = b.budget
        self.assertIsNone(b.receive(packet, "alpha", 1))
        self.assertEqual(b.budget, budget)
        self.assertFalse(b.sent)

    def test_malformed_and_strict_schema(self):
        a, b = pair()
        raw = a.emit("REQUEST", 1)
        malformed = [None, "[]", "not json", "x" * (MAX_BYTES + 1),
                     change(raw, extra=True), change(raw, remaining_budget=True),
                     change(raw, type=[]), change(raw, message_id=""),
                     change(raw, payload={}), change(raw, v="2.0"),
                     change(raw, remaining_budget=-1),
                     raw.replace('"v":"0.1"', '"v":"0.1","v":"0.1"')]
        for candidate in malformed:
            with self.subTest(candidate=str(candidate)[:80]):
                self.assertIsNone(b.receive(candidate, "alpha", 1))
        self.assertFalse(b.seen)
        self.assertFalse(b.sent)
        self.assertEqual(b.budget, 4)

    def test_unknown_peer_and_session(self):
        a, b = pair()
        req = a.emit("REQUEST", 1)
        self.assertIsNone(b.receive(req, "impostor", 1))
        self.assertIsNone(b.receive(change(req, conversation_id="unapproved"), "alpha", 1))
        self.assertFalse(b.seen)

    def test_expiration_terminal(self):
        a, b = pair(deadline=3)
        req = a.emit("REQUEST", 1)
        self.assertIsNone(b.receive(req, "alpha", 3))
        self.assertEqual(b.state, "EXPIRED")
        self.assertIsNone(b.emit("REQUEST", 1))
        self.assertFalse(b.sent)

    def test_honest_one_request_one_response(self):
        a, b = pair(budget=1)
        req = a.emit("REQUEST", 1)
        self.assertEqual(decode(req)["remaining_budget"], 0)
        self.assertIsNotNone(b.receive(req, "alpha", 1))
        self.assertEqual(b.peer_remaining_budget, 0)
        self.assertEqual(b.budget, 1)
        response = b.emit("RESPONSE", 1, in_reply_to=decode(req)["message_id"])
        self.assertIsNotNone(response)
        self.assertIsNotNone(a.receive(response, "beta", 1))
        self.assertEqual((a.budget, b.budget), (0, 0))
        self.assertIsNone(b.emit("REQUEST", 1))
        self.assertIsNone(a.emit("REQUEST", 1))
        self.assertIsNotNone(b.emit("CLOSE", 1))

    def test_incoming_budget_cannot_inflate_local_budget(self):
        a, b = pair(budget=1)
        req = a.emit("REQUEST", 1)
        self.assertIsNotNone(b.receive(change(req, remaining_budget=16), "alpha", 1))
        self.assertEqual(b.peer_remaining_budget, 16)
        self.assertEqual(b.budget, 1)
        self.assertIsNotNone(b.emit("RESPONSE", 1, in_reply_to=decode(req)["message_id"]))
        self.assertEqual(b.budget, 0)
        self.assertIsNotNone(b.receive(change(req, message_id="alpha-extra",
                                             remaining_budget=16), "alpha", 2))
        self.assertEqual(b.budget, 0)
        self.assertIsNone(b.emit("REQUEST", 2))

    def test_incoming_budget_is_advisory_only(self):
        a, b = pair()
        req = a.emit("REQUEST", 1)
        self.assertIsNotNone(b.receive(change(req, remaining_budget=0), "alpha", 1))
        self.assertEqual(b.peer_remaining_budget, 0)
        self.assertEqual(b.budget, 4)
        self.assertIsNotNone(b.emit("RESPONSE", 1, in_reply_to=decode(req)["message_id"]))
        self.assertEqual(b.budget, 3)

    def test_close_terminal(self):
        a, b = pair()
        late = a.emit("REQUEST", 1)
        close = a.emit("CLOSE", 2)
        self.assertEqual(b.receive(close, "alpha", 2)["type"], "CLOSE")
        self.assertIsNone(b.receive(late, "alpha", 3))
        self.assertIsNone(b.emit("REQUEST", 3))
        self.assertEqual(b.state, "CLOSED")
        self.assertFalse(b.sent)

    def test_unsolicited_response_and_ack(self):
        a, b = pair()
        raw = a.emit("REQUEST", 1)
        self.assertIsNone(b.receive(change(raw, type="RESPONSE", in_reply_to="missing"), "alpha", 1))
        self.assertIsNone(b.receive(change(raw, type="ACK", in_reply_to="missing"), "alpha", 1))
        self.assertFalse(b.seen)

    def test_explicit_local_owner_approval(self):
        with self.assertRaises(ValueError):
            Session("alpha", "beta", "fixture", 10, 4, False)
        a, b = pair()
        raw = a.emit("REQUEST", 1, payload="This is an inert fixture, not a command.")
        self.assertIsNotNone(b.receive(raw, "alpha", 1))
        self.assertFalse(b.sent)

    def test_ack_once_per_application_message(self):
        a, b = pair()
        raw = a.emit("REQUEST", 1)
        packet = b.receive(raw, "alpha", 1)
        ref = packet["message_id"]
        ack = b.emit("ACK", 1, in_reply_to=ref)
        self.assertIsNotNone(a.receive(ack, "beta", 1))
        self.assertIsNone(b.emit("ACK", 1, in_reply_to=ref))
        self.assertIsNone(a.receive(change(ack, message_id="beta-99"), "beta", 1))

    def test_registry_does_not_reopen_closed_id(self):
        a = Endpoint("alpha")
        b = Endpoint("beta")
        session = a.open_session("beta", "fixture", 10, 4, True)
        req = session.emit("REQUEST", 1)
        self.assertIsNone(b.receive(req, "alpha", 1))
        b.open_session("alpha", "fixture", 10, 4, True)
        self.assertIsNotNone(b.receive(req, "alpha", 1))
        close = session.emit("CLOSE", 2)
        self.assertIsNotNone(b.receive(close, "alpha", 2))
        with self.assertRaises(ValueError):
            b.open_session("alpha", "fixture", 20, 4, True)
        self.assertIsNone(b.receive(req, "alpha", 3))
        self.assertEqual(b.open_session("alpha", "fresh", 20, 4, True).state, "OPEN")


if __name__ == "__main__":
    unittest.main()
