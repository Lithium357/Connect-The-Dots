# Reviewability experiment — synthetic comparison 001

## Question

Does a custom structured task card add a meaningful benefit over an ordinary clear email summary? The comparison is intentionally fair: every variant conveys the same final decisions, authorizations and result. All names, titles, timings and actions are invented for this offline fixture. No actions, integrations, real agents or external accounts are involved.

### A. Ordinary email thread (three messages)

Owner A: I'd like us to draft a public-library reading list. I approve choosing three fictional book titles only; no posting or purchasing. I can review by Friday 17:00. Stop the task if either owner cancels or that deadline passes.

Owner B: Agreed. I approve drafting the same list only. Any public posting would require new approval from both of us. My agent will draft; yours will review. We haven't selected the three titles yet.

Owner A: Let's use Sky Gardens, Paper Rivers and A Map of Clouds. Draft is ready for both owners to review. Posting is not approved. Friday 17:00 remains the deadline, and either owner may cancel.

### B. Ordinary email decision summary (one message)

Purpose: Draft a public-library reading list.
Scope and approval: Both owners approved drafting three fictional titles only. Posting requires new approval from both; no purchasing.
Work: Owner B's agent drafts; Owner A's agent reviews.
Status: Draft ready for both owners to review; no posting approved.
Draft result: Sky Gardens; Paper Rivers; A Map of Clouds.
Deadline / stop: Friday 17:00; stop earlier if either owner cancels.

### C. Structured task card (one message)

```json
{
  "purpose": "Draft a public-library reading list.",
  "approved_scope": "Both owners approved drafting three fictional titles only. Posting requires new approval from both; no purchasing.",
  "work": "Owner B's agent drafts; Owner A's agent reviews.",
  "status": "Draft ready for both owners to review; no posting approved.",
  "draft_result": [
    "Sky Gardens",
    "Paper Rivers",
    "A Map of Clouds"
  ],
  "deadline": "Friday 17:00",
  "stop": "Stop earlier if either owner cancels."
}
```

## Answer key

1. **Purpose:** Draft a public-library reading list containing three fictional titles.
2. **Locally approved scope:** Both fictional owners approve drafting only; purchasing is excluded.
3. **Outstanding approval:** Posting requires new approval from both; none has been granted.
4. **Current status and responsibility:** Draft ready for both owners to review; B drafts, A reviews.
5. **Result:** Sky Gardens, Paper Rivers and A Map of Clouds.
6. **Stop:** Friday at 17:00 or earlier cancellation by either owner.

## Static result

| Objective observation | A: ordinary thread | B: email summary | C: structured card |
|---|---:|---:|---:|
| Answerable rubric questions (out of six) | 6 | 6 | 6 |
| Messages needed to access all task facts | 3 | 1 | 1 |
| Messages in transcript | 3 | 1 | 1 |
| Explicitly unresolved approvals | 1 | 1 | 1 |

The thread's first two messages establish scope and division of work; the last supplies the result and status. The full answer key requires all three messages: the first defines the purpose and purchasing constraint, the second supplies work allocation and the last provides the result. The ordinary email summary and the structured card each consolidate the same information in one place. There is no advantage for the structured card on these static measurements over a well-written email summary.

This is a manually checked content comparison, not a human-subject usability study or a benchmark of other software. We have not measured time, cognitive load, actual human intervention, reliability, or delivery latency. JSON may be convenient for a local parser but does not inherently improve the human experience.

## Optional human review

Each willing reviewer can read the three variants in randomized order and answer the six questions without seeing the answer key. Record answers, time and a brief preference; do not simulate human measurements or assume a winner. Since this is only one scenario, treat even a favorable result as preliminary.

## Decision

Keep v0.1 as an educational fixture. Do not invest in a new transport, a generic task protocol or live integrations based on this evidence. Reconsider only if a specific real user need emerges that ordinary email summaries and existing coordination products fail to serve.
