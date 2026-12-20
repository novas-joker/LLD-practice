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

## Step 1 — ParkingSpot

### Responsibility

`ParkingSpot` represents one parking space and maintains whether that space is available or occupied.

### Class definition

| Member | Type | Purpose |
|---|---|---|
| `spotId` | `int` | Identifies the parking spot. |
| `isOccupied` | `bool` | Tracks whether the spot is occupied. |
| `occupy()` | `void` | Marks the spot as occupied after checking that it is available. |
| `release()` | `void` | Marks the spot as available. |
| `isAvailable()` | `bool` | Returns whether the spot is available. |

### Important rule

`occupy()` must validate the current state. If the spot is already occupied, the operation is rejected. This keeps the occupancy rule inside the class that owns that state.

### Step 1 UML

```mermaid
classDiagram
    class ParkingSpot {
        -int spotId
        -bool isOccupied
        +occupy() void
        +release() void
        +isAvailable() bool
    }
```

At this stage, the design contains only one class. No relationships have been introduced yet.

---

## Step 2 — ParkingFloor

### Why we introduce this class

A parking facility has floors, and each floor contains parking spots. `ParkingSpot` alone cannot represent or manage a collection of spots on a floor. We therefore introduce `ParkingFloor`.

### Responsibility

`ParkingFloor` represents one floor, maintains its parking spots, and finds the first available spot on that floor.

### Class definition

| Member | Type | Purpose |
|---|---|---|
| `floorNumber` | `int` | Identifies the floor and is used to determine floor search order. |
| `parkingSpots` | `List[ParkingSpot]` | Stores the spots belonging to this floor. |
| `addSpot(spot)` | `void` | Adds a parking spot to the floor. |
| `findAvailableSpot()` | `Optional[ParkingSpot]` | Returns the first available spot on this floor, or `None` if none is available. |
| `getSpots()` | `List[ParkingSpot]` | Returns the spots maintained by the floor. |

### Relationship: ParkingFloor and ParkingSpot

One `ParkingFloor` contains zero or more `ParkingSpot` objects.

We model this as **composition** because the spots are part of the floor's structure in this design.

- A floor owns a collection of spots.
- The floor delegates availability checks to each `ParkingSpot` through `isAvailable()`.
- The floor returns the first available spot.
- If no spot is available on that floor, it returns `None`.

### Step 2 UML — UML grows by adding ParkingFloor

```mermaid
classDiagram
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

    ParkingFloor "1" *-- "0..*" ParkingSpot : contains
```

The UML has now grown from one class to two connected classes.

---

## Step 3 — ParkingLot

### Why we introduce this class

A parking facility can contain multiple floors. `ParkingFloor` can search its own spots, but a higher-level object is needed to maintain the floors and coordinate a search across the entire facility. We therefore introduce `ParkingLot`.

### Responsibility

`ParkingLot` represents the complete parking facility, maintains its floors, and coordinates the search for an available spot across those floors.

### Class definition

| Member | Type | Purpose |
|---|---|---|
| `name` | `str` | Name of the parking facility. |
| `floors` | `List[ParkingFloor]` | Stores the floors belonging to the parking lot. |
| `addFloor(floor)` | `void` | Adds a floor to the parking lot. |
| `findAvailableSpot()` | `Optional[ParkingSpot]` | Returns the first available spot across all floors, or `None` if the lot is full. |
| `getFloors()` | `List[ParkingFloor]` | Returns the floors maintained by the parking lot. |

### Relationship: ParkingLot and ParkingFloor

One `ParkingLot` contains one or more `ParkingFloor` objects.

We model this as **composition** because floors are part of the parking facility's structure in this design.

### Search behaviour

1. `ParkingLot.findAvailableSpot()` considers floors in ascending `floorNumber` order.
2. It calls `findAvailableSpot()` on the current floor.
3. The floor checks its parking spots in their defined order.
4. If a spot is available, the parking lot returns that spot and stops searching.
5. If the current floor has no available spot, the parking lot checks the next floor.
6. If all floors have been checked and none has an available spot, the method returns `None`.

### Step 3 UML — UML grows by adding ParkingLot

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

The UML has now grown from one class, to two connected classes, to three connected classes.

---

## How the UML grows — bottom-up view

### Growth sequence

```mermaid
flowchart TD
    A["Step 1: ParkingSpot<br/>One spot and its occupancy state"]
    B["Step 2: ParkingFloor<br/>Maintains multiple ParkingSpot objects"]
    C["Step 3: ParkingLot<br/>Maintains multiple ParkingFloor objects"]
    A --> B
    B --> C
```

### Final combined class diagram

This is the combined UML after completing Steps 1–3.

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

### Relationship summary

| Parent class | Child class | Relationship | Multiplicity |
|---|---|---|---|
| `ParkingLot` | `ParkingFloor` | Composition | One lot contains one or more floors. |
| `ParkingFloor` | `ParkingSpot` | Composition | One floor contains zero or more spots. |

### Responsibility boundaries

- `ParkingSpot` owns its occupancy state and validates occupation.
- `ParkingFloor` manages its spots and searches within one floor.
- `ParkingLot` manages its floors and coordinates the search across floors.
- A class delegates work to the class responsible for that work instead of directly managing lower-level state.

---

