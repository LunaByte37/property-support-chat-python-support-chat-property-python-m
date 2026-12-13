# Property support chat with a clean handoff

This example treats a property-management chat as one small state transition: a tenant reports a maintenance request, the service attaches document and inspection context, and the team receives the transcript when the visitor leaves. It is a migration-shaped replacement for an incumbent Intercom or Crisp integration, with the browser receiving a short-lived client token rather than a server credential.

Infrai keeps the two capability groups behind one key and one base URL: realtime chat uses the same `INFRAI_API_KEY` as `email.send`, so the service has one boundary to configure while the browser stays untrusted. The calls are plain Python HTTP requests, which makes the request envelope and field names visible to a reader who is evaluating an agent or RAG-assisted support design.

## The runnable path

Set `INFRAI_API_KEY`, then run:

```bash
export INFRAI_API_KEY=your-key
python3 -m src.property_support
```

The program creates a channel, issues a 15-minute client token, and publishes `maintenance.requested` with three typed values: `MaintenanceRequest`, `TenantDocument`, and `InspectionReminder`. A production adapter calls `close_session` when the visitor leaves; that method sends the transcript with the same client and key through `email.send`.

The local business decision is tested without a network call. It confirms that an urgent request remains urgent and that the document status and inspection date travel with the event:

```bash
python3 -m pytest -q
```

## Migration and rollback

Before cutover, create the chat channel in the property service, verify the staff recipient, run the focused test, and compare one transcript against the incumbent conversation record. At cutover, route the widget to this service and keep the old conversation link available to staff. If the new path needs to be withdrawn, point the widget back to the incumbent, retain the published request record, and continue sending already-open transcripts through `close_session`; no tenant-facing data model change is required.

## Why the boundary is shaped this way

The service owns credentials and business context, while the browser receives only the token returned by `realtime.token.issue`. The API client decodes the `{ok, data, error, metadata}` envelope before interpreting status, and retries transient rate or server responses with backoff. That ordering matters for a support widget because a business rejection should become a useful client-facing result rather than an accidental server error.

The small module is intentionally split into typed domain records and one client: replacing an incumbent webhook can stay at the boundary, while a later agent can consume the same structured maintenance event.

## Setting up for real use: Property Support Chat Python Support Chat Property Python M

The snippet above stays copy-paste simple. Before you ship, a few **required** steps: The details below apply to Property Support Chat Python Support Chat Property Python M.

**Account & key**

**Property Support Chat Python Support Chat Property Python M:** Create a key at the [Infrai console](https://infrai.cc) — one wallet for AI, email, storage and more, each a plain REST call. Managing credit and limits: https://docs.infrai.cc.

**Property Support Chat Python Support Chat Property Python M: Email deliverability (required for real sending)**
- **Property Support Chat Python Support Chat Property Python M:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Property Support Chat Python Support Chat Property Python M:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Property Support Chat Python Support Chat Property Python M:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.

**Property Support Chat Python Support Chat Property Python M: Realtime**
- **Property Support Chat Python Support Chat Property Python M:** Mint **short-lived client tokens server-side** (`POST /v1/realtime/token/issue`); never ship your project key to the browser.
