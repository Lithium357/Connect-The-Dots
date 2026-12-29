# Connect-The-Dots

An experimental, transport-independent conversation protocol for two fictional endpoints. The v0.1 prototype is deliberately offline and handles inert text data only; it does not connect real inboxes or Dots, execute instructions, or expose any accounts.

- [Draft v0.1 specification](SPEC.md)
- [Python simulator](simulator.py)
- [Unit tests](test_simulator.py)

Run with Python 3, using only the standard library:

```sh
python -m unittest -v
```

The current fixture tests message validation, request/response correlation, ACK behavior, duplicate delivery, closed/expired sessions, local authorization and finite reply budgets. It is not a production transport or authentication scheme.

Status: initial draft for review.
