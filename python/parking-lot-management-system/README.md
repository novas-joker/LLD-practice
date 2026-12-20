# Parking Lot Management System

A simple, interview-level Low-Level Design (LLD) implementation of a parking lot management system.

## Problem Statement

Design a parking lot system that allows vehicles to enter, get an available parking spot, receive a ticket, and exit with a calculated parking fee.

## Requirements

### Functional Requirements

- **FR-01 — Parking lot structure:** The parking lot contains multiple floors, and each floor contains multiple parking spots.
- **FR-02 — Vehicle entry:** The system allows a vehicle to enter the parking lot.
- **FR-03 — Spot allocation:** The system assigns an available parking spot to an entering vehicle.
- **FR-04 — Ticket generation:** The system generates a parking ticket when a vehicle is assigned a spot.
- **FR-05 — Fee calculation:** The system calculates the parking fee when a vehicle exits.
- **FR-06 — Spot release:** The system releases the occupied parking spot after the vehicle exits.

### Business Rules

- One vehicle occupies exactly one parking spot at a time.
- One parking spot can hold only one vehicle at a time.
- Any vehicle can use any available parking spot. Vehicle categories and spot categories are not part of this version.
- The system assigns the first available spot using a deterministic order: floors first, then spots within each floor.
- A vehicle cannot have more than one active parking session.
- A ticket identifies a parking session.
- Parking charges are calculated using an hourly rate.
- If no parking spot is available, the entry request is rejected.

### Out of Scope

The following features are intentionally excluded from this interview-level version:

- Payment gateway integration.
- User authentication and authorization.
- Parking reservations.
- Multiple parking facilities.
- Different vehicle categories or parking spot categories.
- Distributed systems and microservices.

## Design Goals

- Keep the design simple and understandable in an LLD interview.
- Give each class a clear responsibility.
- Use encapsulation and appropriate object relationships.
- Avoid unnecessary abstractions and design patterns.
- Make core behaviour easy to unit test.

## UML Design

The UML diagram will be added and updated incrementally as the design is developed bottom-up.

<!-- PARKING_LOT_UML_START -->
_ UML diagram pending: add the first class diagram after identifying the initial domain classes._
<!-- PARKING_LOT_UML_END -->

## Implementation Status

- [x] Initial requirements documented.
- [ ] Identify domain classes and responsibilities.
- [ ] Create the UML class diagram incrementally.
- [ ] Define the project structure.
- [ ] Implement classes based on the approved UML.
- [ ] Add unit tests.
- [ ] Integrate and validate the complete flow.

## Interview Scenarios

- A vehicle enters when a spot is available.
- A vehicle enters when all spots are occupied.
- A vehicle attempts to enter while it already has an active parking session.
- A vehicle exits with a valid ticket.
- A vehicle attempts to exit with an invalid or already-used ticket.
- A released spot is assigned to the next entering vehicle.
