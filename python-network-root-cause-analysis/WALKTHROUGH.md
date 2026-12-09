# Code walkthrough

1. timestamp() requires timezone-aware evidence, ensuring cross-platform event order is comparable.
2. analyze() filters to the declared incident window and path, rejects duplicate IDs and sorts timelines chronologically.
3. RULES assigns transparent triage weights to observed signal categories; repeated instances of a signal cannot inflate a candidate.
4. Generic failures alone don't generate a hypothesis. A policy change after the first observed failure stays in the timeline but cannot explain that earlier event.
5. Supporting and counter-observation IDs preserve traceability; the tool marks every hypothesis UNCONFIRMED and presents targeted checks.

## Example incident
Interface errors precede a link-down and BGP failure; the probe then fails. The underlay is a reasonable first investigation, not a proven root cause. Check physical counters and remote link, then expected routes, security and application evidence. DNS success is a limited observation. Confirm causal mechanism, recovery and recurrence prevention before producing an RCA.
