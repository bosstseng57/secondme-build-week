# Compatibility Adapter Report

`governance_event_dict_to_action` maps a legacy governance event dictionary into a `GovernanceAction` draft/planned representation.

Mapped fields:

- event id -> governance action id suffix
- event type -> action type
- tenant id -> tenant scope
- entity type/id -> subject type/id
- evidence json -> governed payload
- risk/trust score -> payload and references
- legacy status/source -> metadata

The adapter is isolated and does not read or write the production database. It does not bypass lifecycle validation.

