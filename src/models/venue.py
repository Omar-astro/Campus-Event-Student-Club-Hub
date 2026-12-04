# ============================================================================
# Zewail Pulse — Venue Domain Model Template (FR-05, FR-06)
# Reference: SDD Figure 4.2 & Section 4.4.3 (Table: Venue)
# Note: Code removed — placeholder comments only.
# ============================================================================

# [PH-42] Venue Lookup & Seating Capacity Invariant Check
# What needs to be built here:
# - Define class Venue with attributes: venueID, buildingName, roomNumber, seatingCapacity.
# - getById(venue_id) and listAll() returning Venue objects/dicts.
# - checkCapacity(venue_id, requested_capacity): enforce domain invariant
#   requested_capacity > 0 and requested_capacity <= Venue.seatingCapacity (FR-06, SDD 2.2).
