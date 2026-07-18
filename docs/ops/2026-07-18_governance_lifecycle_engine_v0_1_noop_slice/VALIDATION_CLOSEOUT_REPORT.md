# Validation and Closeout Report

## Validation

The no-op validation checks:

- effect count is zero
- side effect flag is false
- observation is linked to the action dispatch
- transition history exists

Outcomes supported by the model: `pass`, `fail`, `inconclusive`.

## Closeout

Closeout requires a validation result. Disposition mapping:

- pass -> `completed`
- fail -> `closed_failed`
- inconclusive -> `closed_inconclusive`

Archive requires closed state. Archived actions are immutable.

