# Parking Lot Management System

A simple, interview-level Low-Level Design (LLD) project for managing vehicle entry, parking spot allocation, tickets, parking fees, and vehicle exit.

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
- Any vehicle can use any available parking spot.
- Floors are searched in ascending floor-number order; spots are searched in their defined order within each floor.
- A vehicle cannot have more than one active parking session.
- A ticket identifies a parking session.
- Parking charges are calculated using an hourly rate.
- If no parking spot is available, the entry request is rejected.

### Out of Scope

- Payment gateway integration.
- User authentication and authorization.
- Parking reservations.
- Multiple parking facilities.
- Different vehicle categories or parking spot categories.
- Distributed systems and microservices.

## UML Design — Bottom-Up Progress

The UML is developed incrementally. Each class is introduced after its responsibility and behaviour are discussed and approved.

### Step 1 — ParkingSpot

**Responsibility:** Represents one parking space and maintains its occupancy state.

| Member | Type | Description |
|---|---|---|
| `spotId` | `int` | Identifies the parking spot. |
| `isOccupied` | `bool` | Indicates whether the spot is occupied. |
| `occupy()` | `void` | Checks availability and marks the spot occupied. Rejects the operation if already occupied. |
| `release()` | `void` | Marks the spot as available. |
| `isAvailable()` | `bool` | Returns whether the spot is available. |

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

### Step 2 — ParkingFloor

**Responsibility:** Represents one floor, maintains its parking spots, and finds the first available spot on that floor.

| Member | Type | Description |
|---|---|---|
| `floorNumber` | `int` | Identifies the floor and determines its search order. |
| `parkingSpots` | `List[ParkingSpot]` | Spots belonging to this floor. |
| `addSpot(spot)` | `void` | Adds a spot to the floor. |
| `findAvailableSpot()` | `Optional[ParkingSpot]` | Returns the first available spot, or `None` if no spot is available. |
| `getSpots()` | `List[ParkingSpot]` | Returns the spots maintained by the floor. |

**Relationship:** One `ParkingFloor` contains zero or more `ParkingSpot` objects. This is modelled as composition.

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

### Step 3 — ParkingLot

**Responsibility:** Represents the complete parking facility, maintains its floors, and coordinates the search for an available spot across floors.

| Member | Type | Description |
|---|---|---|
| `name` | `str` | Name of the parking facility. |
| `floors` | `List[ParkingFloor]` | Floors belonging to the parking lot. |
| `addFloor(floor)` | `void` | Adds a floor to the parking lot. |
| `findAvailableSpot()` | `Optional[ParkingSpot]` | Returns the first available spot across all floors, or `None` if the lot is full. |
| `getFloors()` | `List[ParkingFloor]` | Returns the floors maintained by the parking lot. |

**Relationship:** One `ParkingLot` contains one or more `ParkingFloor` objects. This is modelled as composition.

**Search rule:** Floors are searched in ascending `floorNumber` order. The parking lot delegates each floor's spot search to `ParkingFloor.findAvailableSpot()` and returns the first available spot found.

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

### Step 4 — Vehicle

**Responsibility:** Represents a vehicle that uses the parking facility. The class maintains the vehicle's registration identity.

| Member | Type | Description |
|---|---|---|
| `registrationNumber` | `str` | Identifies the vehicle. Set during object creation and immutable afterwards. |
| `getRegistrationNumber()` | `str` | Returns the vehicle's registration number. |

**Design decisions:**

- The registration number is supplied when the `Vehicle` object is created.
- The registration number cannot be changed after creation.
- Vehicle categories and types are not modelled in this version.
- `Vehicle` does not allocate spots, manage floor availability, generate tickets, or calculate fees.
- The vehicle's relationship with a parking spot is associated with a parking visit. That relationship will be modelled when the parking-session class is introduced.

```mermaid
classDiagram
    class Vehicle {
        -str registrationNumber
        +getRegistrationNumber() str
    }
```

## Combined UML — Steps 1–4

The diagram below shows the current design after adding `Vehicle`. Vehicle remains independent for now; its association with a parking spot will be introduced through the parking-session model.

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

    class Vehicle {
        -str registrationNumber
        +getRegistrationNumber() str
    }

    ParkingLot "1" *-- "1..*" ParkingFloor : contains
    ParkingFloor "1" *-- "0..*" ParkingSpot : contains
```
## Step 5 — ParkingSession

### Responsibility

`ParkingSession` represents one complete parking visit of a vehicle. It connects the vehicle with the parking spot allocated for that visit and records when the session starts and ends.

### Design decisions

- One parking session is associated with exactly one `Vehicle`.
- One parking session uses exactly one `ParkingSpot`.
- `sessionId` uniquely identifies the parking session.
- `entryTime` records when the parking session begins.
- `exitTime` is optional and is initially `None`.
- `closeSession()` records the exit time and closes the session.
- A closed session cannot be closed again.
- A vehicle cannot have more than one active parking session.
- `ParkingSession` does not calculate parking fees.

### Individual UML — ParkingSession

```mermaid
classDiagram
    class ParkingSession {
        -int sessionId
        -Vehicle vehicle
        -ParkingSpot parkingSpot
        -datetime entryTime
        -Optional~datetime~ exitTime
        +closeSession() void
        +isActive() bool
    }
```

### Combined UML — Steps 1–5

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

    class Vehicle {
        -str registrationNumber
        +getRegistrationNumber() str
    }

    class ParkingSession {
        -int sessionId
        -Vehicle vehicle
        -ParkingSpot parkingSpot
        -datetime entryTime
        -Optional~datetime~ exitTime
        +closeSession() void
        +isActive() bool
    }

    ParkingLot "1" *-- "1..*" ParkingFloor : contains
    ParkingFloor "1" *-- "0..*" ParkingSpot : contains
    ParkingSession "0..*" --> "1" Vehicle : tracks
    ParkingSession "0..*" --> "1" ParkingSpot : uses
```

## Step 6 — ParkingTicket

### Responsibility

`ParkingTicket` represents the ticket issued to a vehicle when it enters the parking lot. It identifies the parking session associated with that visit.

### Design decisions

- Each parking ticket is associated with exactly one `ParkingSession`.
- Each parking session receives one parking ticket.
- `ticketId` uniquely identifies the ticket.
- `issuedAt` records when the ticket was issued.
- Ticket details are immutable after creation.
- The ticket does not calculate parking fees or manage parking spot availability.
- Ticket ID generation strategy is not finalized yet.

### Individual UML — ParkingTicket

```mermaid
classDiagram
    class ParkingTicket {
        -str ticketId
        -ParkingSession parkingSession
        -datetime issuedAt
    }
```

### Combined UML — Steps 1–6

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

    class Vehicle {
        -str registrationNumber
        +getRegistrationNumber() str
    }

    class ParkingSession {
        -int sessionId
        -Vehicle vehicle
        -ParkingSpot parkingSpot
        -datetime entryTime
        -Optional~datetime~ exitTime
        +closeSession() void
        +isActive() bool
    }

    class ParkingTicket {
        -str ticketId
        -ParkingSession parkingSession
        -datetime issuedAt
    }

    ParkingLot "1" *-- "1..*" ParkingFloor : contains
    ParkingFloor "1" *-- "0..*" ParkingSpot : contains
    ParkingSession "0..*" --> "1" Vehicle : tracks
    ParkingSession "0..*" --> "1" ParkingSpot : uses
    ParkingTicket "1" --> "1" ParkingSession : identifies
```
# Parking Lot Management System — UML Design Steps 7–9

## Step 7 — FeeCalculator

### 1. Responsibility

Calculate the parking fee for a completed parking session using its parking duration and the configured hourly rate.

### 2. Design decisions

- The hourly rate is stored as `Decimal` to avoid floating-point rounding errors in currency calculations.
- Billing uses the **round-up rule**: any started hour is charged as a full hour.
- Examples:
  - 45 minutes = 1 hour charged.
  - 1 hour 10 minutes = 2 hours charged.
  - Exactly 2 hours = 2 hours charged.
- The calculator uses the session's `entryTime` and `exitTime`.
- A fee can only be calculated for a closed session. An active session has no final parking duration.
- `FeeCalculator` calculates the fee only. It does not close sessions, release spots, or process payments.

### 3. Individual UML

```mermaid
classDiagram
    class FeeCalculator {
        -Decimal hourlyRate
        +calculateFee(session: ParkingSession) Decimal
    }

    FeeCalculator ..> ParkingSession : reads duration
```

### 4. Combined UML — Steps 1–7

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

    class Vehicle {
        -str registrationNumber
        +getRegistrationNumber() str
    }

    class ParkingSession {
        -int sessionId
        -Vehicle vehicle
        -ParkingSpot parkingSpot
        -datetime entryTime
        -Optional~datetime~ exitTime
        +closeSession() void
        +isActive() bool
    }

    class ParkingTicket {
        -str ticketId
        -ParkingSession parkingSession
        -datetime issuedAt
    }

    class FeeCalculator {
        -Decimal hourlyRate
        +calculateFee(session: ParkingSession) Decimal
    }

    ParkingLot "1" *-- "1..*" ParkingFloor : contains
    ParkingFloor "1" *-- "0..*" ParkingSpot : contains
    ParkingSession "0..*" --> "1" Vehicle : tracks
    ParkingSession "0..*" --> "1" ParkingSpot : uses
    ParkingTicket "1" --> "1" ParkingSession : identifies
    FeeCalculator ..> ParkingSession : reads duration
```

---

## Step 8 — ParkingManagementService

### 1. Responsibility

Coordinate the vehicle-entry process: check whether the vehicle already has an active session, find an available spot, occupy it, create a parking session, and issue a ticket.

### 2. Design decisions

- The service coordinates existing domain classes; it does not replace their responsibilities.
- It uses `ParkingLot.findAvailableSpot()` to find the first available spot according to the established floor and spot ordering.
- If no spot is available, entry is rejected and no session or ticket is created.
- If the vehicle already has an active session, a second entry is rejected.
- When a spot is found, the service occupies it, creates a session, and creates one ticket for that session.
- The service keeps the active sessions and issued tickets so it can check active vehicle sessions and find a ticket during exit.
- Ticket ID generation is not finalized yet; the implementation must use one agreed unique-ID strategy.
- The service does not calculate parking fees. That is the responsibility of `FeeCalculator`.

### 3. Individual UML

```mermaid
classDiagram
    class ParkingManagementService {
        -ParkingLot parkingLot
        -List~ParkingSession~ activeSessions
        -List~ParkingTicket~ tickets
        +parkVehicle(vehicle: Vehicle) ParkingTicket
        +hasActiveSession(vehicle: Vehicle) bool
    }

    ParkingManagementService --> ParkingLot : uses
    ParkingManagementService o-- ParkingSession : tracks active sessions
    ParkingManagementService o-- ParkingTicket : stores issued tickets
```

### 4. Combined UML — Steps 1–8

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

    class Vehicle {
        -str registrationNumber
        +getRegistrationNumber() str
    }

    class ParkingSession {
        -int sessionId
        -Vehicle vehicle
        -ParkingSpot parkingSpot
        -datetime entryTime
        -Optional~datetime~ exitTime
        +closeSession() void
        +isActive() bool
    }

    class ParkingTicket {
        -str ticketId
        -ParkingSession parkingSession
        -datetime issuedAt
    }

    class FeeCalculator {
        -Decimal hourlyRate
        +calculateFee(session: ParkingSession) Decimal
    }

    class ParkingManagementService {
        -ParkingLot parkingLot
        -List~ParkingSession~ activeSessions
        -List~ParkingTicket~ tickets
        +parkVehicle(vehicle: Vehicle) ParkingTicket
        +hasActiveSession(vehicle: Vehicle) bool
    }

    ParkingLot "1" *-- "1..*" ParkingFloor : contains
    ParkingFloor "1" *-- "0..*" ParkingSpot : contains
    ParkingSession "0..*" --> "1" Vehicle : tracks
    ParkingSession "0..*" --> "1" ParkingSpot : uses
    ParkingTicket "1" --> "1" ParkingSession : identifies
    FeeCalculator ..> ParkingSession : reads duration
    ParkingManagementService --> ParkingLot : uses
    ParkingManagementService o-- ParkingSession : tracks active sessions
    ParkingManagementService o-- ParkingTicket : stores issued tickets
```

---

## Step 9 — Exit operation

### 1. Responsibility

Complete a parking visit when a vehicle exits by finding the ticket, closing its parking session, calculating the parking fee, and releasing the occupied spot.

### 2. Design decisions

- The exit operation is a method of `ParkingManagementService`; a separate exit class is unnecessary for this interview-level design.
- The service finds the ticket using its `ticketId`.
- If the ticket does not exist, the exit request is rejected.
- The service gets the associated `ParkingSession` from the ticket.
- If the session is already closed, the exit request is rejected.
- The service closes the session, calculates the fee using `FeeCalculator`, and releases the session's parking spot.
- The fee is returned to the caller. Payment processing is outside the scope of this project.
- The ticket remains as a record of the completed parking visit.
- The exact ticket ID generation strategy remains to be decided before implementation.

### 3. Individual UML

```mermaid
classDiagram
    class ParkingManagementService {
        -ParkingLot parkingLot
        -List~ParkingSession~ activeSessions
        -List~ParkingTicket~ tickets
        -FeeCalculator feeCalculator
        +parkVehicle(vehicle: Vehicle) ParkingTicket
        +hasActiveSession(vehicle: Vehicle) bool
        +exitVehicle(ticketId: str) Decimal
    }

    ParkingManagementService --> ParkingTicket : finds ticket
    ParkingManagementService --> ParkingSession : closes session
    ParkingManagementService --> FeeCalculator : calculates fee
    ParkingManagementService --> ParkingSpot : releases spot
```

### 4. Combined UML — Steps 1–9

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

    class Vehicle {
        -str registrationNumber
        +getRegistrationNumber() str
    }

    class ParkingSession {
        -int sessionId
        -Vehicle vehicle
        -ParkingSpot parkingSpot
        -datetime entryTime
        -Optional~datetime~ exitTime
        +closeSession() void
        +isActive() bool
    }

    class ParkingTicket {
        -str ticketId
        -ParkingSession parkingSession
        -datetime issuedAt
    }

    class FeeCalculator {
        -Decimal hourlyRate
        +calculateFee(session: ParkingSession) Decimal
    }

    class ParkingManagementService {
        -ParkingLot parkingLot
        -List~ParkingSession~ activeSessions
        -List~ParkingTicket~ tickets
        -FeeCalculator feeCalculator
        +parkVehicle(vehicle: Vehicle) ParkingTicket
        +hasActiveSession(vehicle: Vehicle) bool
        +exitVehicle(ticketId: str) Decimal
    }

    ParkingLot "1" *-- "1..*" ParkingFloor : contains
    ParkingFloor "1" *-- "0..*" ParkingSpot : contains
    ParkingSession "0..*" --> "1" Vehicle : tracks
    ParkingSession "0..*" --> "1" ParkingSpot : uses
    ParkingTicket "1" --> "1" ParkingSession : identifies
    FeeCalculator ..> ParkingSession : reads duration
    ParkingManagementService --> ParkingLot : uses
    ParkingManagementService o-- ParkingSession : tracks active sessions
    ParkingManagementService o-- ParkingTicket : stores issued tickets
    ParkingManagementService --> FeeCalculator : uses
    ParkingManagementService --> ParkingSpot : releases spot
```
