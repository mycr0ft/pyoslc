# SysML domain: what the API promises

The route table is large enough that its shape invites assumptions. This is the contract,
pinned by `tests/unit/test_sysml_verbs.py`.

## The domain is append-only by design

A relationship assertion is evidence about a particular revision of particular artifacts.
Editing it in place destroys the thing that makes it evidence: which baseline it was made
against. Superseding an assertion is a new assertion citing a new baseline, which is why
the overlay records staleness rather than repairing itself.

So:

| Verb | Where | Why |
|---|---|---|
| `GET` collection | every kind | read path, always available |
| `GET` item | every kind | read path |
| `POST` collection | every kind except `namespace`, `type` | create; the two exceptions have no request model, and inventing one to look uniform would be worse than the asymmetry |
| `DELETE` item | every kind | administrative removal; not a semantic operation |
| `PUT` item | **`element`, `relationship` only** | correct metadata on a record that was created wrong; everything else is append-only |
| `PUT` elsewhere | — | returns 405 Method Not Allowed, deliberately |

`POST` on a kind that already holds an identifier is answered with `304 Not Modified`
rather than an update: re-posting the same assertion is not a change, and a client that
reads the status learns it did not add anything.

## What this does not promise

- No `PATCH`, no partial update, no bulk endpoints.
- No transactional grouping: two `POST`s are two records, and a client that needs both or
  neither has to model that itself.
- No schema validation beyond what the request parsers accept. A metadata usage with an
  `annotated_element` naming nothing that exists will be stored; resolution is the
  consumer's problem, because the domain does not own the identifiers it is told about.

## Why document rather than implement

Implementing `PUT` on all 69 kinds would mean inventing update semantics per kind —
merge, replace, or re-derive — with no specification to appeal to and no user asking for
it. That is new debt wearing the costume of old debt. If a caller needs to change an
assertion, the honest move is to `POST` a new one against the current baseline and let the
old one go stale.
