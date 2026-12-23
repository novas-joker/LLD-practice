# Elevator Management System

An interview-level Low-Level Design (LLD) project for managing multiple elevators in a building, processing passenger requests, assigning suitable elevators, and coordinating safe movement.

## Problem Statement

Design an elevator management system for a multi-floor building. Passengers can request an elevator from a floor by selecting UP or DOWN, then select a destination after entering an elevator. The system assigns suitable elevators, maintains elevator states, processes stop requests, and operates doors safely.

The initial design supports one building with multiple elevators and uses a nearest-eligible-elevator scheduling strategy. The design remains extensible so that alternative scheduling algorithms can be added later.

## Requirements

### Functional Requirements

- **FR-01 — Building configuration:** Configure the building's minimum and maximum floors and register elevators.
- **FR-02 — Elevator state:** Track each elevator's current floor, direction, door state, and operational status.
- **FR-03 — Hall request:** Accept a request from a floor with UP or DOWN direction.
- **FR-04 — Destination request:** Accept a destination selected inside an elevator.
- **FR-05 — Elevator assignment:** Assign a suitable elevator to each pending hall request.
- **FR-06 — Stop management:** Maintain the floors an elevator must visit.
- **FR-07 — Movement:** Move an elevator one floor at a time.
- **FR-08 — Stop handling:** Stop at requested floors and serve compatible requests along the route.
- **FR-09 — Door operation:** Open and close doors only when the elevator is stopped.
- **FR-10 — Request lifecycle:** Track requests as pending, assigned, in progress, completed, or cancelled.
- **FR-11 — Elevator availability:** Mark elevators out of service and prevent new assignments to them.
- **FR-12 — Status query:** Retrieve elevator states and outstanding requests.

### Business Rules

- A building has a configured minimum and maximum floor.
- Every elevator belongs to exactly one building.
- An elevator has one direction: `UP`, `DOWN`, or `IDLE`.
- An elevator has one door state: `OPEN` or `CLOSED`.
- An elevator has one operational status: `ACTIVE`, `OUT_OF_SERVICE`, or `MAINTENANCE`.
- Only active elevators can receive new assignments.
- A hall request must contain a valid floor and direction.
- UP is invalid at the highest floor; DOWN is invalid at the lowest floor.
- A destination floor must be within the building's configured range.
- An elevator must not move while its doors are open.
- An elevator must stop before opening its doors.
- An elevator must not move beyond the building's floor range.
- A hall request can be assigned to at most one elevator at a time.
- The elevator serves compatible requests in its current direction before reversing.
- The initial strategy selects the nearest eligible elevator. Ties are resolved by elevator ID.
- If no elevator is eligible, the request remains pending.
- If an assigned elevator becomes unavailable, unfinished hall requests return to pending and can be reassigned.
- Scheduling, movement control, and persistence are separate responsibilities.

### Initial Scheduling Rules

1. Consider only active elevators.
2. An idle elevator is eligible for a valid hall request.
3. An elevator moving UP is eligible for an UP request at or above its current floor.
4. An elevator moving DOWN is eligible for a DOWN request at or below its current floor.
5. Select the eligible elevator with the smallest absolute distance to the request floor.
6. Resolve equal distances by ascending elevator ID.
7. If no elevator is eligible, keep the request pending.

This is a simple baseline strategy, not a claim of globally optimal passenger waiting time.

### Out of Scope

- Real motor, sensor, and door-controller integration.
- Fire-service, earthquake, and other emergency operating modes.
- Passenger weight sensors and overload handling.
- Destination dispatch and passenger grouping.
- Predictive traffic analysis and machine-learning scheduling.
- Multiple buildings or elevator banks.
- Access cards, authentication, and authorization.
- Payment and billing.
- Distributed control across multiple services.
- GUI, mobile application, and notification delivery.

## UML Design — Bottom-Up Progress

The UML is developed incrementally. Each class is introduced after its responsibility, attributes, behaviour, invariants, and relationships are discussed and approved.

### Step 1 — Floor

**Responsibility:** Represents a floor in the building and provides its floor number.

| Member | Type | Description |
|---|---|---|
| `floorNumber` | `int` | Identifies the floor within the building. |
| `getFloorNumber()` | `int` | Returns the floor number. |

**Design decisions:**

- `floorNumber` is immutable after creation.
- The building configuration defines the valid floor range.
- Floor numbers may include zero or negative values for ground or basement levels.
- `Floor` does not assign elevators or process passenger requests.
- Range validation belongs to `Building`.

```mermaid
classDiagram
    class Floor {
        -floorNumber
        +getFloorNumber()
    }
```

### Step 2 — Elevator

**Responsibility:** Represents one elevator car and owns its current floor, movement direction, door state, and operational status.

| Member | Type | Description |
|---|---|---|
| `elevatorId` | `UUID` | Unique elevator identifier. |
| `currentFloor` | `int` | Current floor occupied by the elevator. |
| `direction` | `Direction` | `UP`, `DOWN`, or `IDLE`. |
| `doorState` | `DoorState` | `OPEN` or `CLOSED`. |
| `status` | `ElevatorStatus` | `ACTIVE`, `OUT_OF_SERVICE`, or `MAINTENANCE`. |
| `moveUp()` | `void` | Moves one floor up when movement is allowed. |
| `moveDown()` | `void` | Moves one floor down when movement is allowed. |
| `stop()` | `void` | Stops movement and sets direction to idle. |
| `openDoor()` | `void` | Opens the door only when stopped. |
| `closeDoor()` | `void` | Closes the door. |
| `setOutOfService()` | `void` | Marks the elevator unavailable for new assignments. |
| `isAvailable()` | `bool` | Checks whether the elevator can receive work. |

**Design decisions:**

- `elevatorId` is immutable.
- Movement is allowed only when the elevator is active and its door is closed.
- Each movement method changes the current floor by exactly one.
- The controller validates floor boundaries before requesting movement.
- `openDoor()` is allowed only when the elevator is stopped.
- The elevator does not choose requests or assign itself to passengers.
- Scheduling and route management are kept outside this entity.

```mermaid
classDiagram
    class Elevator {
        -elevatorId
        -currentFloor
        -direction
        -doorState
        -status
        +moveUp()
        +moveDown()
        +stop()
        +openDoor()
        +closeDoor()
        +setOutOfService()
        +isAvailable()
    }
```

### Step 3 — HallRequest

**Responsibility:** Represents a passenger's request for an elevator from a floor in a chosen direction.

| Member | Type | Description |
|---|---|---|
| `requestId` | `UUID` | Unique request identifier. |
| `sourceFloor` | `int` | Floor where the passenger is waiting. |
| `direction` | `Direction` | Requested direction, `UP` or `DOWN`. |
| `status` | `RequestStatus` | `PENDING`, `ASSIGNED`, `IN_PROGRESS`, `COMPLETED`, or `CANCELLED`. |
| `assignedElevatorId` | `Optional[UUID]` | Elevator currently assigned to the request. |
| `createdAt` | `datetime` | Time when the request was created. |
| `assign(elevatorId)` | `void` | Assigns the request to an elevator. |
| `markInProgress()` | `void` | Marks the request as being served. |
| `complete()` | `void` | Marks the request as completed. |
| `cancel()` | `void` | Cancels an unfinished request. |
| `unassign()` | `void` | Returns an unfinished request to pending state. |

**Design decisions:**

- A hall request contains a source floor and a direction.
- `IDLE` is not a valid hall-request direction.
- The request is initially `PENDING`.
- A request can have at most one assigned elevator at a time.
- Invalid lifecycle transitions are rejected.
- The request records passenger intent; it does not choose an elevator or move one.
- The service validates the floor and direction against building boundaries.

```mermaid
classDiagram
    class HallRequest {
        -requestId
        -sourceFloor
        -direction
        -status
        -assignedElevatorId
        -createdAt
        +assign()
        +markInProgress()
        +complete()
        +cancel()
        +unassign()
    }
```

### Step 4 — DestinationRequest

**Responsibility:** Represents a destination floor selected by a passenger from inside an elevator.

| Member | Type | Description |
|---|---|---|
| `requestId` | `UUID` | Unique request identifier. |
| `elevatorId` | `UUID` | Elevator in which the destination was selected. |
| `destinationFloor` | `int` | Floor the passenger wants to reach. |
| `status` | `RequestStatus` | `PENDING`, `IN_PROGRESS`, `COMPLETED`, or `CANCELLED`. |
| `createdAt` | `datetime` | Time when the destination was selected. |
| `complete()` | `void` | Marks the destination request completed. |
| `cancel()` | `void` | Cancels an unfinished destination request. |

**Design decisions:**

- A destination request is associated with exactly one elevator.
- The destination must be within the building's configured floor range.
- A destination equal to the current floor can be completed without movement.
- Multiple passengers may select the same destination. The controller can store the stop once while retaining request records if history is required.
- The request does not move the elevator directly.
- The elevator controller adds the destination floor to its stop collection.

```mermaid
classDiagram
    class DestinationRequest {
        -requestId
        -elevatorId
        -destinationFloor
        -status
        -createdAt
        +complete()
        +cancel()
    }
```

### Step 5 — Building

**Responsibility:** Represents the building configuration and maintains the floors and elevators that belong to the building.

| Member | Type | Description |
|---|---|---|
| `buildingId` | `UUID` | Unique building identifier. |
| `name` | `str` | Building name. |
| `minFloor` | `int` | Lowest configured floor. |
| `maxFloor` | `int` | Highest configured floor. |
| `elevators` | `List[Elevator]` | Elevators operating in the building. |
| `addElevator(elevator)` | `void` | Registers an elevator in the building. |
| `getElevator(elevatorId)` | `Elevator` | Retrieves an elevator by ID. |
| `isValidFloor(floorNumber)` | `bool` | Checks whether a floor is in range. |
| `getElevators()` | `List[Elevator]` | Returns the building's elevators. |

**Design decisions:**

- `buildingId`, `minFloor`, and `maxFloor` are immutable after configuration.
- `minFloor` must be less than or equal to `maxFloor`.
- Elevator IDs must be unique within the building.
- Every registered elevator must start within the configured floor range.
- The building owns the elevator collection but does not implement scheduling.
- The building is the source of truth for valid floor boundaries.

**Relationship:** One building contains one or more elevators.

```mermaid
classDiagram
    class Building {
        -buildingId
        -name
        -minFloor
        -maxFloor
        +addElevator()
        +getElevator()
        +isValidFloor()
        +getElevators()
    }

    class Elevator

    Building "1" *-- "1..*" Elevator : contains
```

## Combined UML — Steps 1–5

```mermaid
classDiagram
    class Floor {
        -floorNumber
        +getFloorNumber()
    }

    class Elevator {
        -elevatorId
        -currentFloor
        -direction
        -doorState
        -status
        +moveUp()
        +moveDown()
        +stop()
        +openDoor()
        +closeDoor()
        +isAvailable()
    }

    class HallRequest {
        -requestId
        -sourceFloor
        -direction
        -status
        -assignedElevatorId
        +assign()
        +complete()
        +cancel()
    }

    class DestinationRequest {
        -requestId
        -elevatorId
        -destinationFloor
        -status
        +complete()
        +cancel()
    }

    class Building {
        -buildingId
        -minFloor
        -maxFloor
        +addElevator()
        +getElevator()
        +isValidFloor()
    }

    Building "1" *-- "1..*" Elevator : contains
```

### Step 6 — ElevatorSchedulingStrategy

**Responsibility:** Defines the contract for selecting an elevator for a hall request.

| Member | Type | Description |
|---|---|---|
| `selectElevator(request, elevators)` | `Optional[Elevator]` | Returns the most suitable eligible elevator, or no result if none is eligible. |

**Design decisions:**

- Scheduling is separate from elevator movement and request persistence.
- The strategy receives the request and current elevator states.
- It returns an eligible elevator or no result.
- The strategy must not mutate elevator or request state.
- Different scheduling algorithms can implement the same contract.
- The first implementation uses nearest eligible elevator.

**Pattern:** Strategy Pattern.

```mermaid
classDiagram
    class ElevatorSchedulingStrategy {
        +selectElevator()
    }

    class NearestEligibleStrategy {
        +selectElevator()
        -isEligible()
        -calculateDistance()
    }

    NearestEligibleStrategy ..|> ElevatorSchedulingStrategy
```

### Step 7 — ElevatorScheduler

**Responsibility:** Uses a scheduling strategy to assign pending hall requests to eligible elevators.

| Member | Type | Description |
|---|---|---|
| `strategy` | `ElevatorSchedulingStrategy` | Scheduling algorithm used for assignment. |
| `assign(request, elevators)` | `Optional[Elevator]` | Selects an elevator and assigns the request. |
| `setStrategy(strategy)` | `void` | Replaces the scheduling strategy. |

**Design decisions:**

- The scheduler delegates elevator selection to the strategy.
- The scheduler assigns the selected elevator to the request.
- If no elevator is eligible, the request remains pending.
- The scheduler does not move elevators or operate doors.
- The scheduler does not own the building's elevator collection.
- Strategy replacement allows new algorithms without rewriting the scheduler.

**Pattern:** Strategy Pattern and Dependency Injection.

```mermaid
classDiagram
    class ElevatorScheduler {
        -strategy
        +assign()
        +setStrategy()
    }

    class ElevatorSchedulingStrategy
    class HallRequest
    class Elevator

    ElevatorScheduler --> ElevatorSchedulingStrategy : uses
    ElevatorScheduler ..> HallRequest : assigns
    ElevatorScheduler ..> Elevator : evaluates
```

### Step 8 — ElevatorController

**Responsibility:** Controls one elevator's route and coordinates its movement, stops, direction changes, and door operations.

| Member | Type | Description |
|---|---|---|
| `elevator` | `Elevator` | Elevator controlled by this controller. |
| `upStops` | `Set[int]` | Requested floors above the elevator. |
| `downStops` | `Set[int]` | Requested floors below the elevator. |
| `addStop(floor)` | `void` | Adds a valid floor to the stop collection. |
| `getNextStop()` | `Optional[int]` | Determines the next stop from current direction and pending stops. |
| `moveOneFloor()` | `void` | Moves one floor toward the next stop. |
| `serveCurrentFloor()` | `void` | Stops and serves requests at the current floor. |
| `updateDirection()` | `void` | Updates direction based on remaining stops. |
| `hasPendingStops()` | `bool` | Checks whether stops remain. |

**Design decisions:**

- Each elevator has one controller responsible for its movement decisions.
- Stops above and below the current floor are maintained separately.
- When moving UP, the nearest pending stop above the current floor is served first.
- When moving DOWN, the nearest pending stop below the current floor is served first.
- When no stops remain in the current direction, the controller may reverse if opposite-direction stops remain.
- When no stops remain, the elevator becomes idle.
- The controller never moves while the door is open.
- The controller opens doors only after stopping at a requested floor.
- Duplicate floor stops are not stored twice.

```mermaid
classDiagram
    class ElevatorController {
        -elevator
        -upStops
        -downStops
        +addStop()
        +getNextStop()
        +moveOneFloor()
        +serveCurrentFloor()
        +updateDirection()
        +hasPendingStops()
    }

    class Elevator

    ElevatorController --> Elevator : controls
```

### Step 9 — Repository Interfaces

**Responsibility:** Define persistence contracts for elevator state and passenger requests. Application services depend on these abstractions rather than concrete database implementations.

#### ElevatorRepository

| Member | Type | Description |
|---|---|---|
| `save(elevator)` | `void` | Persists an elevator state. |
| `findById(elevatorId)` | `Optional[Elevator]` | Finds an elevator by ID. |
| `findByBuildingId(buildingId)` | `List[Elevator]` | Retrieves elevators in a building. |

#### RequestRepository

| Member | Type | Description |
|---|---|---|
| `saveHallRequest(request)` | `void` | Persists a hall request. |
| `saveDestinationRequest(request)` | `void` | Persists a destination request. |
| `findPendingHallRequests()` | `List[HallRequest]` | Retrieves pending hall requests. |
| `findById(requestId)` | `Optional[Request]` | Finds a request by ID. |
| `update(request)` | `void` | Updates request status or assignment. |

**Design decisions:**

- Repository interfaces describe persistence operations, not business workflows.
- PostgreSQL-backed repositories implement these contracts.
- In-memory repositories can be used for unit tests.
- Domain entities do not execute SQL or depend on ORM models.
- State changes that must remain consistent are committed in one transaction.

**Patterns/principles:** Repository Pattern and Dependency Inversion Principle.

```mermaid
classDiagram
    class ElevatorRepository {
        +save()
        +findById()
        +findByBuildingId()
    }

    class RequestRepository {
        +saveHallRequest()
        +saveDestinationRequest()
        +findPendingHallRequests()
        +findById()
        +update()
    }
```

### Step 10 — ElevatorService

**Responsibility:** Coordinates elevator use cases: accepting hall requests, assigning elevators, accepting destination selections, and coordinating controller execution.

| Member | Type | Description |
|---|---|---|
| `building` | `Building` | Building whose elevators are managed. |
| `scheduler` | `ElevatorScheduler` | Assigns hall requests. |
| `controllers` | `Map[UUID, ElevatorController]` | Controller for each elevator. |
| `elevatorRepository` | `ElevatorRepository` | Persists elevator state. |
| `requestRepository` | `RequestRepository` | Persists requests. |
| `requestElevator(floor, direction)` | `HallRequest` | Creates and schedules a hall request. |
| `selectDestination(elevatorId, floor)` | `DestinationRequest` | Creates a destination request for an elevator. |
| `processPendingRequests()` | `void` | Attempts to assign pending hall requests. |
| `stepElevator(elevatorId)` | `void` | Advances one elevator by one control step. |
| `getElevatorStatus(elevatorId)` | `Elevator` | Returns the current elevator state. |

**Design decisions:**

- The service validates request floors against the building.
- The service validates hall-call direction at building boundaries.
- The service creates a hall request and asks the scheduler to assign it.
- If no elevator is eligible, the request remains pending.
- Once assigned, the service adds the pickup floor to the selected controller.
- A destination selection is validated and added to that elevator's controller.
- The controller, not the service, decides the next stop and movement step.
- The service persists state changes through repository abstractions.
- The service does not contain the scheduling algorithm or low-level movement rules.

**Pattern/principle:** Service Layer, Dependency Injection, Repository Pattern, and Strategy Pattern.

```mermaid
classDiagram
    class ElevatorService {
        -building
        -scheduler
        -controllers
        -elevatorRepository
        -requestRepository
        +requestElevator()
        +selectDestination()
        +processPendingRequests()
        +stepElevator()
        +getElevatorStatus()
    }

    class Building
    class ElevatorScheduler
    class ElevatorController
    class ElevatorRepository
    class RequestRepository

    ElevatorService --> Building : uses
    ElevatorService --> ElevatorScheduler : schedules
    ElevatorService --> ElevatorController : coordinates
    ElevatorService --> ElevatorRepository : persists
    ElevatorService --> RequestRepository : persists
```

## Combined UML — Steps 1–10

```mermaid
classDiagram
    class Floor {
        -floorNumber
        +getFloorNumber()
    }

    class Elevator {
        -elevatorId
        -currentFloor
        -direction
        -doorState
        -status
        +moveUp()
        +moveDown()
        +stop()
        +openDoor()
        +closeDoor()
        +isAvailable()
    }

    class HallRequest {
        -requestId
        -sourceFloor
        -direction
        -status
        -assignedElevatorId
        +assign()
        +complete()
        +cancel()
    }

    class DestinationRequest {
        -requestId
        -elevatorId
        -destinationFloor
        -status
        +complete()
        +cancel()
    }

    class Building {
        -buildingId
        -minFloor
        -maxFloor
        +addElevator()
        +getElevator()
        +isValidFloor()
    }

    class ElevatorSchedulingStrategy {
        +selectElevator()
    }

    class NearestEligibleStrategy {
        +selectElevator()
        -isEligible()
        -calculateDistance()
    }

    class ElevatorScheduler {
        -strategy
        +assign()
        +setStrategy()
    }

    class ElevatorController {
        -elevator
        -upStops
        -downStops
        +addStop()
        +getNextStop()
        +moveOneFloor()
        +serveCurrentFloor()
        +updateDirection()
    }

    class ElevatorRepository {
        +save()
        +findById()
        +findByBuildingId()
    }

    class RequestRepository {
        +saveHallRequest()
        +saveDestinationRequest()
        +findPendingHallRequests()
        +findById()
        +update()
    }

    class ElevatorService {
        -building
        -scheduler
        -controllers
        -elevatorRepository
        -requestRepository
        +requestElevator()
        +selectDestination()
        +processPendingRequests()
        +stepElevator()
        +getElevatorStatus()
    }

    Building "1" *-- "1..*" Elevator : contains
    NearestEligibleStrategy ..|> ElevatorSchedulingStrategy
    ElevatorScheduler --> ElevatorSchedulingStrategy : uses
    ElevatorController --> Elevator : controls
    ElevatorService --> Building
    ElevatorService --> ElevatorScheduler
    ElevatorService --> ElevatorController
    ElevatorService --> ElevatorRepository
    ElevatorService --> RequestRepository
```

## Database Design

Database: PostgreSQL.

The database stores building configuration, elevator state, and passenger requests. Stop sets can initially be maintained by the controller in memory and reconstructed from active destination and assigned hall requests after a restart.

### Tables

#### buildings

| Column | Type | Constraint |
|---|---|---|
| `id` | `UUID` | Primary Key |
| `name` | `VARCHAR(150)` | Not Null |
| `min_floor` | `INTEGER` | Not Null |
| `max_floor` | `INTEGER` | Not Null |
| `created_at` | `TIMESTAMPTZ` | Not Null |

#### elevators

| Column | Type | Constraint |
|---|---|---|
| `id` | `UUID` | Primary Key |
| `building_id` | `UUID` | Foreign Key to `buildings.id` |
| `current_floor` | `INTEGER` | Not Null |
| `direction` | `VARCHAR(10)` | Not Null |
| `door_state` | `VARCHAR(10)` | Not Null |
| `status` | `VARCHAR(20)` | Not Null |
| `updated_at` | `TIMESTAMPTZ` | Not Null |

#### hall_requests

| Column | Type | Constraint |
|---|---|---|
| `id` | `UUID` | Primary Key |
| `building_id` | `UUID` | Foreign Key to `buildings.id` |
| `source_floor` | `INTEGER` | Not Null |
| `direction` | `VARCHAR(10)` | Not Null |
| `status` | `VARCHAR(20)` | Not Null |
| `assigned_elevator_id` | `UUID` | Nullable Foreign Key to `elevators.id` |
| `created_at` | `TIMESTAMPTZ` | Not Null |
| `completed_at` | `TIMESTAMPTZ` | Nullable |

#### destination_requests

| Column | Type | Constraint |
|---|---|---|
| `id` | `UUID` | Primary Key |
| `elevator_id` | `UUID` | Foreign Key to `elevators.id` |
| `destination_floor` | `INTEGER` | Not Null |
| `status` | `VARCHAR(20)` | Not Null |
| `created_at` | `TIMESTAMPTZ` | Not Null |
| `completed_at` | `TIMESTAMPTZ` | Nullable |

### Entity Relationship Diagram

```mermaid
erDiagram
    BUILDINGS ||--o{ ELEVATORS : contains
    BUILDINGS ||--o{ HALL_REQUESTS : receives
    ELEVATORS ||--o{ HALL_REQUESTS : assigned_to
    ELEVATORS ||--o{ DESTINATION_REQUESTS : serves

    BUILDINGS {
        string id PK
        string name
        int min_floor
        int max_floor
        datetime created_at
    }

    ELEVATORS {
        string id PK
        string building_id FK
        int current_floor
        string direction
        string door_state
        string status
        datetime updated_at
    }

    HALL_REQUESTS {
        string id PK
        string building_id FK
        int source_floor
        string direction
        string status
        string assigned_elevator_id FK
        datetime created_at
        datetime completed_at
    }

    DESTINATION_REQUESTS {
        string id PK
        string elevator_id FK
        int destination_floor
        string status
        datetime created_at
        datetime completed_at
    }
```

### Database Constraints

- `min_floor` must be less than or equal to `max_floor`.
- Every elevator must reference an existing building.
- Elevator direction must be `UP`, `DOWN`, or `IDLE`.
- Door state must be `OPEN` or `CLOSED`.
- Elevator status must be `ACTIVE`, `OUT_OF_SERVICE`, or `MAINTENANCE`.
- Every hall request must reference an existing building.
- An assigned elevator must belong to the same building as the hall request.
- A hall request direction must be `UP` or `DOWN`.
- A completed request must have a completion timestamp.
- A destination request must reference an existing elevator.
- Destination and source floors must be within the building's floor range. Cross-table floor-range validation is enforced by the application service or a database trigger.
- A request must not be assigned to multiple elevators.

## Core Workflows

### Hall Request and Elevator Assignment

```mermaid
flowchart TD
    A[Passenger presses UP or DOWN] --> B[Validate floor and direction]
    B --> C{Request valid}
    C -->|No| X[Reject request]
    C -->|Yes| D[Create pending hall request]
    D --> E[Load active elevators]
    E --> F[Run scheduling strategy]
    F --> G{Eligible elevator found}
    G -->|No| H[Keep request pending]
    G -->|Yes| I[Assign elevator]
    I --> J[Add pickup floor to controller]
    J --> K[Persist assignment]
```

### Destination Selection

```mermaid
flowchart TD
    A[Passenger selects destination] --> B[Find elevator]
    B --> C{Elevator active}
    C -->|No| X[Reject request]
    C -->|Yes| D[Validate destination floor]
    D --> E{Destination valid}
    E -->|No| X
    E -->|Yes| F[Create destination request]
    F --> G[Add destination stop to controller]
    G --> H[Persist request]
```

### Elevator Movement and Stop Handling

```mermaid
flowchart TD
    A[Controller receives control step] --> B{Door closed}
    B -->|No| C[Do not move]
    B -->|Yes| D[Find next stop]
    D --> E{Stop available}
    E -->|No| F[Set elevator idle]
    E -->|Yes| G{At target floor}
    G -->|Yes| H[Stop elevator]
    H --> I[Open door]
    I --> J[Complete requests for floor]
    J --> K[Close door]
    K --> D
    G -->|No| L[Move one floor]
    L --> D
```

## Concurrency and State Management

### Concurrent Hall Requests

Two passengers may press the hall button on the same floor and direction at nearly the same time.

The initial design may create separate request records while allowing the controller to store one pickup stop for that floor. Request deduplication can be introduced later as an explicit policy.

To prevent two workers from assigning the same pending request:

1. Begin a database transaction.
2. Lock the pending hall request row using `SELECT ... FOR UPDATE`, or claim it with an atomic conditional update.
3. Verify that the request is still pending.
4. Select an eligible elevator using the latest available elevator state.
5. Assign the request to that elevator.
6. Commit the transaction.

If no elevator is eligible, leave the request pending.

### Concurrent Elevator Control

Only one control worker should advance a particular elevator at a time.

- Use a per-elevator lock or database lease/version check.
- Read the latest elevator state before moving.
- Validate that the door is closed and the elevator is active.
- Apply one movement step.
- Persist the updated state and release the lock.
- Reject stale updates using an optimistic version column if multiple workers may update the same elevator.

### Elevator Becomes Unavailable

1. Mark the elevator `OUT_OF_SERVICE`.
2. Stop accepting new assignments for it.
3. Find unfinished hall requests assigned to it.
4. Return those requests to `PENDING` and clear their assignment.
5. Re-run scheduling for pending hall requests.
6. Keep destination requests associated with the unavailable elevator for recovery or manual handling; do not silently move them to another elevator.

### Door and Movement Safety

- Never move while the door is open.
- Never open the door between floors.
- Stop at a valid floor before opening the door.
- Do not move outside the building's configured floor range.
- Do not accept movement commands for an out-of-service elevator.

These are software-level invariants for the LLD. Real elevator safety requires certified hardware interlocks and controller systems; this project does not replace them.

## API Design

| Method | Endpoint | Responsibility |
|---|---|---|
| `POST` | `/buildings` | Create a building configuration. |
| `GET` | `/buildings/{building_id}` | Retrieve building configuration. |
| `POST` | `/buildings/{building_id}/elevators` | Register an elevator. |
| `GET` | `/buildings/{building_id}/elevators` | List building elevators. |
| `GET` | `/elevators/{elevator_id}` | Retrieve elevator state. |
| `POST` | `/buildings/{building_id}/hall-requests` | Create a hall request. |
| `POST` | `/elevators/{elevator_id}/destinations` | Select an elevator destination. |
| `POST` | `/elevators/{elevator_id}/control-step` | Execute one controller step for simulation. |
| `POST` | `/elevators/{elevator_id}/out-of-service` | Mark an elevator unavailable. |
| `GET` | `/buildings/{building_id}/requests` | List building requests. |

### Hall Request

```json
{
  "source_floor": 3,
  "direction": "UP"
}
```

### Hall Request Response

```json
{
  "request_id": "request-001",
  "source_floor": 3,
  "direction": "UP",
  "status": "ASSIGNED",
  "assigned_elevator_id": "elevator-002"
}
```

### Destination Request

```json
{
  "destination_floor": 8
}
```

### Destination Request Response

```json
{
  "request_id": "destination-001",
  "elevator_id": "elevator-002",
  "destination_floor": 8,
  "status": "PENDING"
}
```

## Exception Handling

| Exception | Description |
|---|---|
| `BuildingNotFoundException` | Requested building does not exist. |
| `InvalidFloorException` | Floor is outside the building range. |
| `InvalidDirectionException` | Hall request direction is invalid for the selected floor. |
| `ElevatorNotFoundException` | Requested elevator does not exist. |
| `ElevatorUnavailableException` | Elevator is out of service or under maintenance. |
| `ElevatorDoorOpenException` | Movement was requested while the door is open. |
| `ElevatorAlreadyMovingException` | An incompatible movement command was requested. |
| `RequestNotFoundException` | Passenger request does not exist. |
| `RequestAlreadyAssignedException` | Request already has an active elevator assignment. |
| `InvalidRequestStateException` | Request lifecycle transition is invalid. |
| `NoEligibleElevatorException` | No elevator can currently serve the request. |
| `DuplicateElevatorException` | Elevator ID is already registered in the building. |

Suggested HTTP mapping:

| HTTP Status | Meaning |
|---|---|
| `400` | Invalid business operation or state transition. |
| `404` | Building, elevator, or request not found. |
| `409` | Assignment or state conflict. |
| `422` | Invalid request data. |
| `500` | Unexpected internal error. |

## Project Structure

```text
elevator-management/
|
|-- app/
|   |-- main.py
|   |
|   |-- domain/
|   |   |-- entities/
|   |   |   |-- floor.py
|   |   |   |-- elevator.py
|   |   |   |-- building.py
|   |   |   |-- hall_request.py
|   |   |   |-- destination_request.py
|   |   |
|   |   |-- enums/
|   |   |   |-- direction.py
|   |   |   |-- door_state.py
|   |   |   |-- elevator_status.py
|   |   |   |-- request_status.py
|   |   |
|   |   |-- exceptions/
|   |       |-- domain_exceptions.py
|   |
|   |-- application/
|   |   |-- services/
|   |   |   |-- elevator_service.py
|   |   |
|   |   |-- scheduling/
|   |   |   |-- elevator_scheduling_strategy.py
|   |   |   |-- nearest_eligible_strategy.py
|   |   |   |-- elevator_scheduler.py
|   |   |
|   |   |-- controllers/
|   |       |-- elevator_controller.py
|   |
|   |-- infrastructure/
|   |   |-- repositories/
|   |   |   |-- elevator_repository.py
|   |   |   |-- request_repository.py
|   |   |
|   |   |-- database/
|   |       |-- connection.py
|   |       |-- models.py
|   |       |-- transaction.py
|   |
|   |-- api/
|   |   |-- routes/
|   |   |   |-- buildings.py
|   |   |   |-- elevators.py
|   |   |   |-- requests.py
|   |   |
|   |   |-- schemas/
|   |       |-- building_schema.py
|   |       |-- elevator_schema.py
|   |       |-- request_schema.py
|   |
|   |-- dependencies/
|       |-- container.py
|
|-- tests/
|   |-- unit/
|   |   |-- test_floor.py
|   |   |-- test_elevator.py
|   |   |-- test_hall_request.py
|   |   |-- test_destination_request.py
|   |   |-- test_scheduler.py
|   |   |-- test_elevator_controller.py
|   |   |-- test_elevator_service.py
|   |
|   |-- integration/
|   |   |-- test_repositories.py
|   |   |-- test_request_assignment.py
|   |   |-- test_elevator_state.py
|   |
|   |-- api/
|       |-- test_elevator_api.py
|
|-- .env.example
|-- .gitignore
|-- requirements.txt
|-- docker-compose.yml
|-- README.md
```

## Technology Stack

- **Language:** Python
- **API:** FastAPI
- **Database:** PostgreSQL
- **ORM:** SQLAlchemy
- **Validation:** Pydantic
- **Testing:** Pytest and HTTPX
- **Containerization:** Docker and Docker Compose
- **Version control:** Git

## Testing Strategy

Testing framework: `pytest`.

### Entity Unit Tests

| Test Case | Expected Result |
|---|---|
| Create elevator at valid floor | Success. |
| Create elevator outside building range | Validation error. |
| Move active elevator with closed door | Moves one floor. |
| Move elevator with open door | Rejected. |
| Open door while elevator is moving | Rejected. |
| Stop moving elevator | Direction becomes idle. |
| Move above maximum floor | Rejected. |
| Move below minimum floor | Rejected. |
| Mark elevator out of service | Elevator becomes unavailable. |
| Create valid UP hall request | Success. |
| Create UP request at highest floor | Rejected. |
| Create DOWN request at lowest floor | Rejected. |
| Assign pending request | Assigned. |
| Assign an already assigned request | Rejected. |
| Complete an active request | Completed. |
| Cancel a completed request | Rejected. |
| Create valid destination request | Success. |
| Select destination outside building range | Rejected. |

### ElevatorScheduler Tests

| Test Case | Expected Result |
|---|---|
| One idle elevator is available | Idle elevator selected. |
| Several idle elevators are available | Nearest elevator selected. |
| Two eligible elevators have equal distance | Elevator ID tie-breaker used. |
| Elevator moving UP toward an UP request | Eligible. |
| Elevator moving DOWN toward a DOWN request | Eligible. |
| Elevator moving away from a request | Not eligible in initial strategy. |
| Elevator is out of service | Not eligible. |
| No eligible elevator exists | Request remains pending. |
| New scheduling strategy is injected | Scheduler delegates to it. |

### ElevatorController Tests

| Test Case | Expected Result |
|---|---|
| Add a valid stop above current floor | Added to up stops. |
| Add a valid stop below current floor | Added to down stops. |
| Add duplicate stop | Only one stop stored. |
| Elevator moving UP with multiple up stops | Nearest up stop selected. |
| Elevator moving DOWN with multiple down stops | Nearest down stop selected. |
| No stops remain | Elevator becomes idle. |
| Current floor is a requested stop | Elevator stops and serves it. |
| Door is open | Movement is not performed. |
| Current direction has no more stops but opposite stops exist | Direction reverses. |

### ElevatorService Tests

| Test Case | Expected Result |
|---|---|
| Valid hall request | Request created and scheduled. |
| Invalid floor request | Rejected. |
| Invalid direction at building boundary | Rejected. |
| No elevator eligible | Request remains pending. |
| Destination selected for active elevator | Destination stop added. |
| Destination selected for unavailable elevator | Rejected. |
| Elevator becomes unavailable | New assignments are prevented. |
| Pending requests exist | Service retries assignment. |
| Elevator status requested | Current state returned. |

### Integration Tests

- PostgreSQL connectivity.
- Foreign key constraints.
- Building floor-range validation.
- Elevator and request persistence.
- Request assignment transaction.
- Concurrent attempts to assign the same pending request.
- Concurrent control steps for one elevator.
- Recovery of pending requests after an elevator becomes unavailable.
- Persistence and retrieval of elevator state.

## Design Principles and Patterns Summary

| Principle / Pattern | Application |
|---|---|
| Single Responsibility Principle | Separate elevator state, request lifecycle, scheduling, control, and persistence. |
| Open/Closed Principle | Add scheduling algorithms without rewriting the scheduler. |
| Liskov Substitution Principle | Scheduling strategies honour the same contract. |
| Interface Segregation Principle | Keep elevator and request persistence contracts focused. |
| Dependency Inversion Principle | Services depend on repository and strategy abstractions. |
| Strategy Pattern | Encapsulate elevator assignment algorithms. |
| Repository Pattern | Abstract persistence operations. |
| Service Layer Pattern | Coordinate application use cases. |
| Dependency Injection | Supply repositories, scheduler, and controllers externally. |

## Future Scope

- SCAN and LOOK scheduling strategies.
- Direction-aware batching and destination grouping.
- Priority handling for emergency and service elevators.
- Elevator capacity and passenger load tracking.
- Maintenance scheduling and health monitoring.
- Fire and emergency operating modes.
- Multiple elevator banks and buildings.
- Real-time event streaming for elevator state.
- Metrics for average waiting time, journey time, and elevator utilization.
- Simulation of passenger traffic patterns.

## Interview Preparation Questions

1. Why should elevator state and elevator scheduling be separate?
2. What is the difference between a hall request and a destination request?
3. Why is Strategy Pattern useful for elevator scheduling?
4. How does the nearest-eligible strategy work?
5. How would you prevent two workers from controlling the same elevator simultaneously?
6. How should the elevator behave when it has requests in both directions?
7. What is the difference between SCAN and LOOK scheduling?
8. How would you reassign requests when an elevator becomes unavailable?
9. How would you handle two passengers requesting the same floor and direction?
10. How would you add elevator capacity constraints?
11. How would you measure average passenger waiting time?
12. Why are hardware safety interlocks outside the responsibility of this software design?

## Implementation Roadmap

The implementation follows the same bottom-up process used in the previous LLD exercises.

- [ ] Step 1 — Floor
- [ ] Step 2 — Elevator
- [ ] Step 3 — HallRequest
- [ ] Step 4 — DestinationRequest
- [ ] Step 5 — Building
- [ ] Step 6 — ElevatorSchedulingStrategy
- [ ] Step 7 — ElevatorScheduler
- [ ] Step 8 — ElevatorController
- [ ] Step 9 — Repository interfaces
- [ ] Step 10 — ElevatorService
- [ ] Database implementation
- [ ] API implementation
- [ ] Unit and integration tests
- [ ] Final design review
