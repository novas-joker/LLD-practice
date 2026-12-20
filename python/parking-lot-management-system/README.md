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

## UML Design

This section documents the Parking Lot design incrementally using a bottom-up approach. Each component is added after its responsibility and behaviour are agreed.

### Step 2 — ParkingFloor

#### Responsibility

`ParkingFloor` represents one floor in the parking facility. It maintains the parking spots on that floor and finds the first available spot.

#### Attributes

| Attribute | Type | Description |
|---|---|---|
| `floorNumber` | `int` | Identifies the floor and determines its search order. |
| `parkingSpots` | `List[ParkingSpot]` | The parking spots belonging to this floor. |

#### Methods

| Method | Return type | Description |
|---|---|---|
| `addSpot(spot)` | `void` | Adds a parking spot to the floor. |
| `findAvailableSpot()` | `Optional[ParkingSpot]` | Returns the first available spot on this floor; returns `None` if none is available. |
| `getSpots()` | `List[ParkingSpot]` | Returns the spots maintained by this floor. |

#### Relationship

One `ParkingFloor` contains zero or more `ParkingSpot` objects. This is modelled as composition because the spots are part of the floor's structure in this system.

#### Design decisions

- A floor searches its spots in their defined order.
- `findAvailableSpot()` returns the first available spot.
- If every spot on the floor is occupied, it returns `None`.
- The floor does not decide which floor should be searched next; that responsibility belongs to `ParkingLot`.

### Step 3 — ParkingLot

#### Responsibility

`ParkingLot` represents the complete parking facility. It maintains its floors and coordinates the search for an available parking spot across them.

#### Attributes

| Attribute | Type | Description |
|---|---|---|
| `name` | `str` | Name of the parking facility. |
| `floors` | `List[ParkingFloor]` | The floors belonging to the parking lot. |

#### Methods

| Method | Return type | Description |
|---|---|---|
| `addFloor(floor)` | `void` | Adds a floor to the parking lot. |
| `findAvailableSpot()` | `Optional[ParkingSpot]` | Returns the first available spot across all floors; returns `None` if the entire lot is full. |
| `getFloors()` | `List[ParkingFloor]` | Returns the floors maintained by the parking lot. |

#### Relationship

One `ParkingLot` contains one or more `ParkingFloor` objects. This is modelled as composition.

#### Design decisions

- Floors are searched in ascending `floorNumber` order.
- For each floor, `ParkingLot` delegates the spot search to `ParkingFloor.findAvailableSpot()`.
- The first available spot found is returned.
- If no floor has an available spot, `findAvailableSpot()` returns `None`.
- `ParkingLot` coordinates the search; it does not directly manage the occupancy state of individual spots.

### Combined UML — Steps 2 and 3

The following diagram shows the relationship between `ParkingLot`, `ParkingFloor`, and `ParkingSpot`.

```mermaid
classDiagram
    class ParkingLot {
        -str name
        -List~ParkingFloor~ floors
        +addFloor(floor: ParkingFloor) void
        +findAvailableSpot() Optional~ParkingSpot~
        +getFloors() List~ParkingFloor~
    }

    class ParkingFloor {
        -int floorNumber
        -List~ParkingSpot~ parkingSpots
        +addSpot(spot: ParkingSpot) void
        +findAvailableSpot() Optional~ParkingSpot~
        +getSpots() List~ParkingSpot~
    }

    class ParkingSpot {
        -int spotId
        -bool isOccupied
        +occupy() void
        +release() void
        +isAvailable() bool
    }

    ParkingLot "1" *-- "1..*" ParkingFloor : contains
    ParkingFloor "1" *-- "0..*" ParkingSpot : contains
```

#### Search flow

1. `ParkingLot.findAvailableSpot()` considers floors in ascending floor-number order.
2. It calls `findAvailableSpot()` on the current floor.
3. The floor checks its spots in their defined order.
4. If a spot is found, the search stops and that spot is returned.
5. If the floor has no available spot, the parking lot checks the next floor.
6. If all floors are full, the result is `None`.

#### Current design status

- [x] Step 2 — `ParkingFloor` approved.
- [x] Step 3 — `ParkingLot` approved.

