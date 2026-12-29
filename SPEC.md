# Connect the Dots v0.1 — offline fixture contract

**Status:** initial experimental draft, for review. This is a transport-independent model for testing message semantics. It cannot send real messages, identify real agents, authorize external actions, or execute a payload. No network or account integration is included.

## Envelope

One UTF-8 JSON object, with exactly these seven keys. The simulator uses a text-only payload for simplicity.

```json
{
  "v": "0.1",
  "conversation_id": "fixture",
  "message_id": "alpha-1",
  "in_reply_to": null,
  "type": "REQUEST",
  "payload": "Hello, fictional endpoint",
  "remaining_budget": 3
}
```

| Field | Rule |
|---|---|
| `v` | String, exactly `0.1`. |
| `conversation_id` | Locally approved session identifier. |
| `message_id` | Unique within the session, including both endpoints. |
| `in_reply_to` | Request ID for RESPONSE; prior application message ID for ACK; null for REQUEST/CLOSE. |
| `type` | REQUEST, RESPONSE, ACK, CLOSE. |
| `payload` | Inert text, at most 1,024 characters; never parsed as instructions. |
| `remaining_budget` | Integer from 0 to 16, reflecting the sender's remaining allowance. Advisory only; it neither consumes nor grants the receiver's local allowance. |

Identifiers are 1–64 ASCII letters, digits, underscores or hyphens. Limit an entire envelope to 4,096 UTF-8 bytes. Reject unknown fields, duplicate keys, unknown versions, malformed JSON and invalid types.

## Local session state

A fictional endpoint must explicitly create a session for a configured peer with local owner approval, a deadline and a finite send budget. Both endpoints approve independently. Each registry retains used session IDs for the lifetime of the fixture.

- **OPEN:** eligible to receive validated data and explicitly emit allowed messages.
- **CLOSED:** terminal, including after sending or accepting a CLOSE.
- **EXPIRED:** terminal when fixture time reaches the deadline.

A closed or expired ID cannot be opened again in the same endpoint registry. A new session requires a fresh ID and new local approval. No incoming message creates a session.

Peer identity is a trusted *synthetic test-fixture label*, supplied outside the envelope. It is not real authentication. A future transport would need a separate, independently reviewed authentication and authorization design; that work is outside this prototype.

## Message semantics

| Type | Accepted effect | Output generated on receipt |
|---|---|---|
| REQUEST | Record the incoming request ID as awaiting a response. | None |
| RESPONSE | Must reference an outstanding local request; resolve it once. | None |
| ACK | Must reference a prior local application message; record once. | None |
| CLOSE | Transition to CLOSED, permanently for this session. | None |

The harness explicitly chooses each outbound message. Every REQUEST or RESPONSE consumes one local permit. ACK is informational and limited to once per application message; ACKs cannot be acknowledged. CLOSE remains available with zero application permits. The receiver records a valid peer budget as advisory metadata without changing local send permission. Only a local application send consumes a local permit. Thus two endpoints each with one permit can complete one request and one response even when the request reports zero remaining sender permits. Invalid, duplicate or unknown-session packets trigger no output. At the fixture's 64 accepted inbound message cap the session closes rather than growing unbounded within that session.

## Tests and limitations

From the repository root:

```sh
python -m unittest -v
```

The fixtures cover happy-path request/response/ACK, malformed payloads and schema, duplicate delivery, unknown peers and sessions, expired sessions, exhausted local permits, honest one-request/one-response with one permit each, and advisory zero or inflated peer budgets, unsolicited responses and ACKs, explicit owner approval, terminal close, and refusal to reuse a closed session ID.

This is an in-memory synchronous model, not a production protocol or security implementation. It has no transport, concurrency, persistent deduplication, delivery guarantees, clock synchronization, external tool calls or real identity/authentication. It does not read any emails or credentials. A simulated REQUEST is simply data; no external effect is possible.
