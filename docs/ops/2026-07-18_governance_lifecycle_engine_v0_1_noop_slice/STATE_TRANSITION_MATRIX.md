# State Transition Matrix

## Main Path

| From | To | Required |
|---|---|---|
| draft | planned | valid planning transition |
| planned | waiting_approval | approval requirement identified |
| waiting_approval | approved | active approval binding |
| approved | dispatched | dispatch result |
| dispatched | observed | observation record |
| observed | validated | validation result |
| validated | closed | closeout record and validation outcome |
| closed | archived | closed lifecycle |

## Exception Paths

| From | To | Meaning |
|---|---|---|
| draft/planned/waiting_approval/approved | cancelled | operator cancellation |
| planned/waiting_approval/approved | expired | policy/time expiration |
| waiting_approval | rejected | approval rejected |
| dispatched/observed/validated | failed | dispatch or validation failure disposition |

Archived, cancelled, expired, rejected, and failed are terminal in v0.1.

