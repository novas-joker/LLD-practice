# Library Management System

A simple, interview-level Low-Level Design (LLD) project for managing a library catalogue, physical book copies, member registration, book borrowing, returns, and borrowing history.

## Problem Statement

Design a library management system that allows members to search for books, borrow available physical copies, and return borrowed copies. The system must maintain catalogue information, physical inventory, member records, and loan history while enforcing borrowing rules.

## Requirements

### Functional Requirements

- **FR-01 — Catalogue management:** Add and maintain book catalogue records.
- **FR-02 — Physical inventory:** Add multiple physical copies for a catalogue book.
- **FR-03 — Member registration:** Register and maintain library members.
- **FR-04 — Book search:** Search books by title, author, ISBN, or category.
- **FR-05 — Availability:** Check the availability of individual physical copies.
- **FR-06 — Borrowing:** Allow an eligible member to borrow an available copy.
- **FR-07 — Return:** Allow a member to return an active loan.
- **FR-08 — Borrowing limits:** Enforce borrowing limits based on membership type.
- **FR-09 — Loan history:** Maintain current loans and historical loan records.
- **FR-10 — Overdue tracking:** Determine whether an active loan has passed its due date.

### Business Rules

- A `Book` represents catalogue information; a `BookCopy` represents one physical copy.
- One book can have zero or more physical copies.
- One physical copy can have only one active loan at a time.
- A member can have multiple active loans, subject to their borrowing limit.
- Only active members can borrow books.
- A physical copy must be available before it can be borrowed.
- Borrowing duration and borrowing limit are determined by the member's borrowing policy.
- A returned loan cannot be returned again.
- A loan's due date must not be earlier than its borrowing date.
- A returned loan records its return timestamp.
- Borrowing a copy and creating its loan must be treated as one atomic operation.
- Returning a copy and closing its loan must be treated as one atomic operation.

### Out of Scope

- Fine calculation and fine payment.
- Payment gateway integration.
- Book reservations and waiting lists.
- Digital book lending and DRM.
- Multiple library branches.
- Inter-library transfers.
- User authentication and authorization.
- Notifications through email or SMS.
- Distributed systems and microservices.

## UML Design — Bottom-Up Progress

The UML is developed incrementally. Each class is introduced after its responsibility, attributes, behaviour, and relationships are discussed and approved.

### Step 1 — Book

**Responsibility:** Represents the catalogue information of a book. It maintains bibliographic details and allows valid metadata updates.

| Member | Type | Description |
|---|---|---|
| `bookId` | `UUID` | Uniquely identifies the catalogue book. |
| `isbn` | `str` | ISBN of the book; required and unique in the catalogue. |
| `title` | `str` | Title of the book; required. |
| `author` | `str` | Author of the book; required. |
| `category` | `Optional[str]` | Category or subject classification. |
| `publisher` | `Optional[str]` | Publisher name. |
| `publicationYear` | `Optional[int]` | Publication year, when known. |
| `updateMetadata(...)` | `void` | Updates permitted catalogue metadata after validation. |
| `getDetails()` | `BookDetails` | Returns the book's catalogue details. |

**Design decisions:**

- `bookId` is generated when the book is created and is immutable afterwards.
- ISBN, title, and author are mandatory.
- ISBN is stored as a string because it can contain hyphens and leading zeroes.
- ISBN uniqueness is enforced by the catalogue repository/database.
- A `Book` does not track whether a particular copy is borrowed.
- A `Book` does not own borrowing rules, loan records, or physical copy state.
- Physical inventory is introduced through `BookCopy`.

```mermaid
classDiagram
    class Book {
        -UUID bookId
        -str isbn
        -str title
        -str author
        -Optional~str~ category
        -Optional~str~ publisher
        -Optional~int~ publicationYear
        +updateMetadata(...) void
        +getDetails() BookDetails
    }
```

### Step 2 — BookCopy

**Responsibility:** Represents one physical copy of a catalogue book and maintains that copy's availability state.

| Member | Type | Description |
|---|---|---|
| `copyId` | `UUID` | Uniquely identifies the physical copy. |
| `bookId` | `UUID` | Identifies the catalogue book to which the copy belongs. |
| `barcode` | `str` | Unique physical-copy barcode. |
| `status` | `CopyStatus` | Current state: `AVAILABLE` or `BORROWED`. |
| `location` | `Optional[str]` | Shelf or physical location. |
| `markBorrowed()` | `void` | Changes an available copy to borrowed; rejects an invalid transition. |
| `markAvailable()` | `void` | Changes a borrowed copy to available; rejects an invalid transition. |
| `isAvailable()` | `bool` | Returns whether the copy is available. |

**Design decisions:**

- Each physical copy has its own `copyId` and unique barcode.
- Multiple copies can reference the same `Book`.
- `BookCopy` owns its availability state.
- `BookCopy` does not decide whether a member is eligible to borrow.
- `BookCopy` does not create loans or calculate due dates.
- The application service coordinates copy state changes with loan persistence.

**Relationship:** One `Book` is associated with zero or more `BookCopy` objects. Each `BookCopy` belongs to exactly one `Book`.

```mermaid
classDiagram
    class Book {
        -UUID bookId
        -str isbn
        -str title
        -str author
    }

    class BookCopy {
        -UUID copyId
        -UUID bookId
        -str barcode
        -CopyStatus status
        -Optional~str~ location
        +markBorrowed() void
        +markAvailable() void
        +isAvailable() bool
    }

    Book "1" --> "0..*" BookCopy : has copies
```

### Step 3 — Member

**Responsibility:** Represents a registered library member and maintains the member's identity, membership type, and account status.

| Member | Type | Description |
|---|---|---|
| `memberId` | `UUID` | Uniquely identifies the member. |
| `name` | `str` | Member's name. |
| `email` | `str` | Member's email address. |
| `membershipType` | `MembershipType` | Membership category, such as `STUDENT` or `FACULTY`. |
| `status` | `MemberStatus` | Membership state, such as `ACTIVE` or `INACTIVE`. |
| `activate()` | `void` | Activates the membership. |
| `deactivate()` | `void` | Deactivates the membership. |
| `isActive()` | `bool` | Returns whether the member is active. |

**Design decisions:**

- `memberId` is generated during creation and is immutable.
- Membership type is stored on the member, while the rules for that type are defined by a borrowing policy.
- A member does not calculate their own borrowing limit or loan duration.
- A member does not directly create or close loans.
- Only active members are eligible to borrow.
- Email uniqueness is enforced by the member repository/database.

```mermaid
classDiagram
    class Member {
        -UUID memberId
        -str name
        -str email
        -MembershipType membershipType
        -MemberStatus status
        +activate() void
        +deactivate() void
        +isActive() bool
    }
```

### Step 4 — Loan

**Responsibility:** Represents one borrowing transaction between a member and a physical book copy. It records the borrowing period and the loan's lifecycle.

| Member | Type | Description |
|---|---|---|
| `loanId` | `UUID` | Uniquely identifies the loan. |
| `memberId` | `UUID` | Identifies the member who borrowed the copy. |
| `copyId` | `UUID` | Identifies the borrowed physical copy. |
| `borrowedAt` | `datetime` | Timestamp when the loan begins. |
| `dueAt` | `datetime` | Timestamp by which the copy should be returned. |
| `returnedAt` | `Optional[datetime]` | Timestamp when the copy was returned; initially `None`. |
| `status` | `LoanStatus` | Loan state, initially `ACTIVE` and later `RETURNED`. |
| `close(returnedAt)` | `void` | Records the return timestamp and closes the active loan. |
| `isActive()` | `bool` | Returns whether the loan is active. |
| `isOverdue(now)` | `bool` | Returns whether an active loan is past its due date. |

**Design decisions:**

- A loan references one member and one physical copy.
- A member and a physical copy can each have multiple historical loans.
- A physical copy can have only one active loan at a time.
- `returnedAt` is `None` while the loan is active.
- `close()` rejects an already closed loan.
- The loan validates that its due date is not earlier than its borrowing timestamp.
- Overdue status is derived from the due date and current time; it does not require a separate persisted status for the initial design.
- `Loan` does not update the physical copy's status directly. The application service coordinates both changes.

**Relationships:**
- One `Member` can be associated with zero or more `Loan` records.
- One `BookCopy` can be associated with zero or more historical `Loan` records.
- Each `Loan` references exactly one member and one physical copy.

```mermaid
classDiagram
    class Loan {
        -UUID loanId
        -UUID memberId
        -UUID copyId
        -datetime borrowedAt
        -datetime dueAt
        -Optional~datetime~ returnedAt
        -LoanStatus status
        +close(returnedAt: datetime) void
        +isActive() bool
        +isOverdue(now: datetime) bool
    }

    class Member
    class BookCopy

    Loan "*" --> "1" Member : borrowed by
    Loan "*" --> "1" BookCopy : for copy
```

## Combined UML — Steps 1–4

The diagram below shows the domain model after introducing `Book`, `BookCopy`, `Member`, and `Loan`.

```mermaid
classDiagram
    class Book {
        -UUID bookId
        -str isbn
        -str title
        -str author
        -Optional~str~ category
        -Optional~str~ publisher
        -Optional~int~ publicationYear
        +updateMetadata(...) void
        +getDetails() BookDetails
    }

    class BookCopy {
        -UUID copyId
        -UUID bookId
        -str barcode
        -CopyStatus status
        -Optional~str~ location
        +markBorrowed() void
        +markAvailable() void
        +isAvailable() bool
    }

    class Member {
        -UUID memberId
        -str name
        -str email
        -MembershipType membershipType
        -MemberStatus status
        +activate() void
        +deactivate() void
        +isActive() bool
    }

    class Loan {
        -UUID loanId
        -UUID memberId
        -UUID copyId
        -datetime borrowedAt
        -datetime dueAt
        -Optional~datetime~ returnedAt
        -LoanStatus status
        +close(returnedAt: datetime) void
        +isActive() bool
        +isOverdue(now: datetime) bool
    }

    Book "1" --> "0..*" BookCopy : has copies
    Member "1" --> "0..*" Loan : borrowing history
    BookCopy "1" --> "0..*" Loan : loan history
```

### Step 5 — BorrowingPolicy

**Responsibility:** Defines the borrowing rules applicable to a membership type, including the maximum number of active loans and the allowed loan duration.

| Member | Type | Description |
|---|---|---|
| `getBorrowingLimit()` | `int` | Returns the maximum number of active loans allowed. |
| `getLoanDuration()` | `int` | Returns the allowed loan duration in days. |

**Design decisions:**

- `BorrowingPolicy` is an abstraction implemented by concrete membership policies.
- The initial implementations are `StudentBorrowingPolicy` and `FacultyBorrowingPolicy`.
- Student policy allows 3 active loans for 14 days.
- Faculty policy allows 10 active loans for 30 days.
- Borrowing rules are not hardcoded inside `BorrowService`.
- New policies can be added by implementing the same contract.
- The policy provides rules; it does not create loans or update repositories.

**Pattern:** Strategy Pattern.

```mermaid
classDiagram
    class BorrowingPolicy {
        <<interface>>
        +getBorrowingLimit() int
        +getLoanDuration() int
    }

    class StudentBorrowingPolicy {
        +getBorrowingLimit() int
        +getLoanDuration() int
    }

    class FacultyBorrowingPolicy {
        +getBorrowingLimit() int
        +getLoanDuration() int
    }

    BorrowingPolicy <|.. StudentBorrowingPolicy
    BorrowingPolicy <|.. FacultyBorrowingPolicy
```

### Step 6 — BorrowingPolicyFactory

**Responsibility:** Creates the appropriate `BorrowingPolicy` implementation based on a member's membership type.

| Member | Type | Description |
|---|---|---|
| `create(membershipType)` | `BorrowingPolicy` | Returns the matching policy implementation or rejects an unsupported type. |

**Design decisions:**

- The factory centralizes policy object creation.
- `STUDENT` maps to `StudentBorrowingPolicy`.
- `FACULTY` maps to `FacultyBorrowingPolicy`.
- Unsupported membership types are rejected explicitly.
- The factory does not validate whether a member is active.
- The factory does not perform borrowing or persistence operations.

**Pattern:** Factory Pattern.

```mermaid
classDiagram
    class BorrowingPolicy {
        <<interface>>
        +getBorrowingLimit() int
        +getLoanDuration() int
    }

    class StudentBorrowingPolicy
    class FacultyBorrowingPolicy

    class BorrowingPolicyFactory {
        +create(membershipType: MembershipType) BorrowingPolicy
    }

    BorrowingPolicy <|.. StudentBorrowingPolicy
    BorrowingPolicy <|.. FacultyBorrowingPolicy
    BorrowingPolicyFactory ..> BorrowingPolicy : creates
```

### Step 7 — Repository Interfaces

**Responsibility:** Define persistence contracts for catalogue books, physical copies, members, and loans. Application services depend on these abstractions rather than concrete database implementations.

#### BookRepository

| Member | Type | Description |
|---|---|---|
| `saveBook(book)` | `void` | Persists a catalogue book. |
| `findBookById(bookId)` | `Optional[Book]` | Finds a book by ID. |
| `findBookByIsbn(isbn)` | `Optional[Book]` | Finds a book by ISBN. |
| `searchBooks(criteria)` | `List[Book]` | Searches the catalogue. |
| `saveCopy(copy)` | `void` | Persists a physical copy. |
| `findCopyById(copyId)` | `Optional[BookCopy]` | Finds a physical copy by ID. |

#### MemberRepository

| Member | Type | Description |
|---|---|---|
| `save(member)` | `void` | Persists a member. |
| `findById(memberId)` | `Optional[Member]` | Finds a member by ID. |
| `findByEmail(email)` | `Optional[Member]` | Finds a member by email. |

#### LoanRepository

| Member | Type | Description |
|---|---|---|
| `save(loan)` | `void` | Persists a loan. |
| `findById(loanId)` | `Optional[Loan]` | Finds a loan by ID. |
| `getActiveLoans(memberId)` | `List[Loan]` | Gets a member's active loans. |
| `getLoanHistory(memberId)` | `List[Loan]` | Gets a member's loan history. |
| `findActiveLoanByCopyId(copyId)` | `Optional[Loan]` | Finds the active loan for a physical copy. |

**Design decisions:**

- Repository interfaces belong to the application/domain boundary, not to the database implementation.
- PostgreSQL repositories implement these contracts.
- In-memory repositories can be used for fast unit tests.
- Persistence details must not leak into domain entities.
- The database must enforce one active loan per physical copy, in addition to application-level checks.

**Patterns/principles:** Repository Pattern and Dependency Inversion Principle.

```mermaid
classDiagram
    class BookRepository {
        <<interface>>
        +saveBook(book: Book) void
        +findBookById(bookId: UUID) Optional~Book~
        +findBookByIsbn(isbn: str) Optional~Book~
        +searchBooks(criteria) List~Book~
        +saveCopy(copy: BookCopy) void
        +findCopyById(copyId: UUID) Optional~BookCopy~
    }

    class MemberRepository {
        <<interface>>
        +save(member: Member) void
        +findById(memberId: UUID) Optional~Member~
        +findByEmail(email: str) Optional~Member~
    }

    class LoanRepository {
        <<interface>>
        +save(loan: Loan) void
        +findById(loanId: UUID) Optional~Loan~
        +getActiveLoans(memberId: UUID) List~Loan~
        +getLoanHistory(memberId: UUID) List~Loan~
        +findActiveLoanByCopyId(copyId: UUID) Optional~Loan~
    }
```

### Step 8 — BookService

**Responsibility:** Coordinate catalogue management and physical-copy registration through the book repository.

| Member | Type | Description |
|---|---|---|
| `bookRepository` | `BookRepository` | Repository abstraction used for catalogue and copy persistence. |
| `addBook(book)` | `Book` | Validates and adds a catalogue book. |
| `getBook(bookId)` | `Book` | Retrieves a book by ID. |
| `searchBooks(criteria)` | `List[Book]` | Searches the catalogue. |
| `addCopy(bookId, copy)` | `BookCopy` | Adds a physical copy to an existing book. |

**Design decisions:**

- The service coordinates catalogue use cases.
- It does not implement database queries directly.
- It checks that the parent book exists before adding a copy.
- Duplicate ISBN and barcode checks are supported by repository/database constraints.
- It does not perform borrowing or returning operations.

```mermaid
classDiagram
    class BookService {
        -BookRepository bookRepository
        +addBook(book: Book) Book
        +getBook(bookId: UUID) Book
        +searchBooks(criteria) List~Book~
        +addCopy(bookId: UUID, copy: BookCopy) BookCopy
    }

    class BookRepository {
        <<interface>>
    }

    BookService --> BookRepository : uses
```

### Step 9 — MemberService

**Responsibility:** Coordinate member registration and member retrieval through the member repository.

| Member | Type | Description |
|---|---|---|
| `memberRepository` | `MemberRepository` | Repository abstraction for member persistence. |
| `registerMember(member)` | `Member` | Registers a new member. |
| `getMember(memberId)` | `Member` | Retrieves a member. |
| `deactivateMember(memberId)` | `void` | Deactivates a member. |

**Design decisions:**

- Member registration and retrieval are separate from borrowing operations.
- The service does not calculate borrowing limits.
- Duplicate email addresses are rejected.
- Deactivating a member prevents new borrowing requests.
- Existing loans remain in the loan history and must still be returnable.

```mermaid
classDiagram
    class MemberService {
        -MemberRepository memberRepository
        +registerMember(member: Member) Member
        +getMember(memberId: UUID) Member
        +deactivateMember(memberId: UUID) void
    }

    class MemberRepository {
        <<interface>>
    }

    MemberService --> MemberRepository : uses
```

### Step 10 — BorrowService

**Responsibility:** Coordinate the borrowing use case by validating the member, applying the borrowing policy, checking copy availability, creating a loan, and updating the physical copy state.

| Member | Type | Description |
|---|---|---|
| `memberRepository` | `MemberRepository` | Retrieves member information. |
| `bookRepository` | `BookRepository` | Retrieves and updates physical copies. |
| `loanRepository` | `LoanRepository` | Retrieves active loans and persists new loans. |
| `policyFactory` | `BorrowingPolicyFactory` | Creates the member's borrowing policy. |
| `borrow(memberId, copyId)` | `Loan` | Executes the borrowing use case. |

**Design decisions:**

- The member must exist and be active.
- The physical copy must exist and be available.
- The service obtains the policy corresponding to the member's membership type.
- The number of active loans must be below the policy's borrowing limit.
- The due date is calculated from the current time and policy loan duration.
- A new `Loan` is created for the member and physical copy.
- The copy is marked borrowed.
- Loan creation and copy-state update must occur in one transaction.
- A database row lock or equivalent concurrency control must prevent two simultaneous requests from borrowing the same copy.
- A partial unique index on active loans provides an additional database-level safeguard.

**Pattern/principle:** Service Layer, Strategy Pattern, Factory Pattern, and Dependency Inversion.

```mermaid
classDiagram
    class BorrowService {
        -MemberRepository memberRepository
        -BookRepository bookRepository
        -LoanRepository loanRepository
        -BorrowingPolicyFactory policyFactory
        +borrow(memberId: UUID, copyId: UUID) Loan
    }

    class MemberRepository {
        <<interface>>
    }

    class BookRepository {
        <<interface>>
    }

    class LoanRepository {
        <<interface>>
    }

    class BorrowingPolicyFactory {
        +create(membershipType: MembershipType) BorrowingPolicy
    }

    BorrowService --> MemberRepository : validates member
    BorrowService --> BookRepository : checks and updates copy
    BorrowService --> LoanRepository : checks and saves loan
    BorrowService --> BorrowingPolicyFactory : obtains policy
```

### Step 11 — ReturnService

**Responsibility:** Coordinate the return use case by locating an active loan, closing it, and making its physical copy available again.

| Member | Type | Description |
|---|---|---|
| `loanRepository` | `LoanRepository` | Retrieves and updates loan records. |
| `bookRepository` | `BookRepository` | Retrieves and updates physical copies. |
| `returnBook(loanId)` | `Loan` | Completes an active loan and releases the copy. |

**Design decisions:**

- The loan must exist and be active.
- The physical copy associated with the loan must exist.
- The loan is closed with the current return timestamp.
- The physical copy is marked available.
- Loan closure and copy-state update must happen in one transaction.
- Returning an already returned loan is rejected.
- Fine calculation is not part of this service in the initial scope.
- Existing loan history is preserved.

```mermaid
classDiagram
    class ReturnService {
        -LoanRepository loanRepository
        -BookRepository bookRepository
        +returnBook(loanId: UUID) Loan
    }

    class LoanRepository {
        <<interface>>
    }

    class BookRepository {
        <<interface>>
    }

    ReturnService --> LoanRepository : finds and closes loan
    ReturnService --> BookRepository : releases copy
```

## Combined UML — Steps 1–11

```mermaid
classDiagram
    class Book {
        -UUID bookId
        -str isbn
        -str title
        -str author
        -Optional~str~ category
        -Optional~str~ publisher
        -Optional~int~ publicationYear
        +updateMetadata(...) void
        +getDetails() BookDetails
    }

    class BookCopy {
        -UUID copyId
        -UUID bookId
        -str barcode
        -CopyStatus status
        -Optional~str~ location
        +markBorrowed() void
        +markAvailable() void
        +isAvailable() bool
    }

    class Member {
        -UUID memberId
        -str name
        -str email
        -MembershipType membershipType
        -MemberStatus status
        +activate() void
        +deactivate() void
        +isActive() bool
    }

    class Loan {
        -UUID loanId
        -UUID memberId
        -UUID copyId
        -datetime borrowedAt
        -datetime dueAt
        -Optional~datetime~ returnedAt
        -LoanStatus status
        +close(returnedAt: datetime) void
        +isActive() bool
        +isOverdue(now: datetime) bool
    }

    class BorrowingPolicy {
        <<interface>>
        +getBorrowingLimit() int
        +getLoanDuration() int
    }

    class StudentBorrowingPolicy
    class FacultyBorrowingPolicy

    class BorrowingPolicyFactory {
        +create(membershipType: MembershipType) BorrowingPolicy
    }

    class BookRepository {
        <<interface>>
        +saveBook(book: Book) void
        +findBookById(bookId: UUID) Optional~Book~
        +searchBooks(criteria) List~Book~
        +saveCopy(copy: BookCopy) void
        +findCopyById(copyId: UUID) Optional~BookCopy~
    }

    class MemberRepository {
        <<interface>>
        +save(member: Member) void
        +findById(memberId: UUID) Optional~Member~
    }

    class LoanRepository {
        <<interface>>
        +save(loan: Loan) void
        +findById(loanId: UUID) Optional~Loan~
        +getActiveLoans(memberId: UUID) List~Loan~
        +getLoanHistory(memberId: UUID) List~Loan~
    }

    class BookService {
        -BookRepository bookRepository
        +addBook(book: Book) Book
        +getBook(bookId: UUID) Book
        +searchBooks(criteria) List~Book~
        +addCopy(bookId: UUID, copy: BookCopy) BookCopy
    }

    class MemberService {
        -MemberRepository memberRepository
        +registerMember(member: Member) Member
        +getMember(memberId: UUID) Member
        +deactivateMember(memberId: UUID) void
    }

    class BorrowService {
        -MemberRepository memberRepository
        -BookRepository bookRepository
        -LoanRepository loanRepository
        -BorrowingPolicyFactory policyFactory
        +borrow(memberId: UUID, copyId: UUID) Loan
    }

    class ReturnService {
        -LoanRepository loanRepository
        -BookRepository bookRepository
        +returnBook(loanId: UUID) Loan
    }

    Book "1" --> "0..*" BookCopy : has copies
    Member "1" --> "0..*" Loan : borrowing history
    BookCopy "1" --> "0..*" Loan : loan history

    BorrowingPolicy <|.. StudentBorrowingPolicy
    BorrowingPolicy <|.. FacultyBorrowingPolicy
    BorrowingPolicyFactory ..> BorrowingPolicy : creates

    BookService --> BookRepository
    MemberService --> MemberRepository

    BorrowService --> MemberRepository
    BorrowService --> BookRepository
    BorrowService --> LoanRepository
    BorrowService --> BorrowingPolicyFactory

    ReturnService --> LoanRepository
    ReturnService --> BookRepository
```

## Database Design

Database: PostgreSQL.

### Tables

#### books

| Column | Type | Constraint |
|---|---|---|
| `id` | `UUID` | Primary Key |
| `isbn` | `VARCHAR(20)` | Unique, Not Null |
| `title` | `VARCHAR(255)` | Not Null |
| `author` | `VARCHAR(255)` | Not Null |
| `category` | `VARCHAR(100)` | Nullable |
| `publisher` | `VARCHAR(255)` | Nullable |
| `publication_year` | `INTEGER` | Nullable |

#### book_copies

| Column | Type | Constraint |
|---|---|---|
| `id` | `UUID` | Primary Key |
| `book_id` | `UUID` | Foreign Key to `books.id` |
| `barcode` | `VARCHAR(100)` | Unique, Not Null |
| `status` | `VARCHAR(20)` | Not Null |
| `location` | `VARCHAR(100)` | Nullable |

#### members

| Column | Type | Constraint |
|---|---|---|
| `id` | `UUID` | Primary Key |
| `name` | `VARCHAR(150)` | Not Null |
| `email` | `VARCHAR(255)` | Unique, Not Null |
| `membership_type` | `VARCHAR(30)` | Not Null |
| `status` | `VARCHAR(20)` | Not Null |

#### loans

| Column | Type | Constraint |
|---|---|---|
| `id` | `UUID` | Primary Key |
| `member_id` | `UUID` | Foreign Key to `members.id` |
| `copy_id` | `UUID` | Foreign Key to `book_copies.id` |
| `borrowed_at` | `TIMESTAMPTZ` | Not Null |
| `due_at` | `TIMESTAMPTZ` | Not Null |
| `returned_at` | `TIMESTAMPTZ` | Nullable |
| `status` | `VARCHAR(20)` | Not Null |

### Entity Relationship Diagram

```mermaid
erDiagram
    BOOKS ||--o{ BOOK_COPIES : contains
    MEMBERS ||--o{ LOANS : borrows
    BOOK_COPIES ||--o{ LOANS : has_history

    BOOKS {
        uuid id PK
        string isbn UK
        string title
        string author
        string category
        string publisher
        int publication_year
    }

    BOOK_COPIES {
        uuid id PK
        uuid book_id FK
        string barcode UK
        string status
        string location
    }

    MEMBERS {
        uuid id PK
        string name
        string email UK
        string membership_type
        string status
    }

    LOANS {
        uuid id PK
        uuid member_id FK
        uuid copy_id FK
        datetime borrowed_at
        datetime due_at
        datetime returned_at
        string status
    }
```

### Database Constraints

- ISBN must be unique.
- Barcode must be unique.
- Member email must be unique.
- Every physical copy must reference an existing book.
- Every loan must reference an existing member and physical copy.
- A physical copy must not have more than one active loan.
- A returned loan must have a non-null return timestamp.
- An active loan must have a null return timestamp.
- `due_at` must not be earlier than `borrowed_at`.

Prevent multiple active loans for one physical copy:

```sql
CREATE UNIQUE INDEX unique_active_loan_per_copy
ON loans (copy_id)
WHERE status = 'ACTIVE';
```

## Core Workflows

### Borrow Book Workflow

```mermaid
flowchart TD
    A[Borrow request: member and copy] --> B[Find member]
    B --> C{Member exists?}
    C -->|No| X[Reject request]
    C -->|Yes| D{Member active?}
    D -->|No| X
    D -->|Yes| E[Create borrowing policy]
    E --> F[Get active loans]
    F --> G{Below borrowing limit?}
    G -->|No| X
    G -->|Yes| H[Lock and find physical copy]
    H --> I{Copy available?}
    I -->|No| X
    I -->|Yes| J[Create loan]
    J --> K[Mark copy borrowed]
    K --> L[Commit transaction]
    L --> M[Return loan details]
```

### Return Book Workflow

```mermaid
flowchart TD
    A[Return request: loan ID] --> B[Find loan]
    B --> C{Loan exists?}
    C -->|No| X[Reject request]
    C -->|Yes| D{Loan active?}
    D -->|No| X
    D -->|Yes| E[Find physical copy]
    E --> F[Close loan with return timestamp]
    F --> G[Mark copy available]
    G --> H[Commit transaction]
    H --> I[Return confirmation]
```

### Search Books Workflow

```mermaid
flowchart TD
    A[Search request] --> B[Validate search criteria]
    B --> C[BookService]
    C --> D[BookRepository]
    D --> E[Search catalogue]
    E --> F[Return matching books]
```

## Concurrency and Transaction Management

### Borrowing Concurrency

Two members may attempt to borrow the same physical copy at the same time. Application-level availability checks alone are insufficient.

The borrowing operation should:

1. Begin a database transaction.
2. Lock the relevant `book_copies` row using `SELECT ... FOR UPDATE`.
3. Validate the member and membership status.
4. Check the member's active-loan count.
5. Verify that the copy is available.
6. Create the loan record.
7. Update the copy status to `BORROWED`.
8. Commit the transaction.

If any operation fails, roll back the transaction.

The partial unique index on active loans is an additional database-level safeguard.

### Return Transaction

The return operation should:

1. Begin a database transaction.
2. Lock and retrieve the active loan.
3. Retrieve and lock the associated physical copy.
4. Set the loan's return timestamp and status.
5. Change the copy status to `AVAILABLE`.
6. Commit the transaction.

A failed operation must not leave the loan and copy in inconsistent states.

## API Design

| Method | Endpoint | Responsibility |
|---|---|---|
| `POST` | `/books` | Add a catalogue book. |
| `GET` | `/books` | List catalogue books. |
| `GET` | `/books/{book_id}` | Retrieve a book. |
| `GET` | `/books/search` | Search books. |
| `POST` | `/books/{book_id}/copies` | Add a physical copy. |
| `POST` | `/members` | Register a member. |
| `GET` | `/members/{member_id}` | Retrieve member details. |
| `POST` | `/loans/borrow` | Borrow a physical copy. |
| `POST` | `/loans/{loan_id}/return` | Return a physical copy. |
| `GET` | `/members/{member_id}/loans` | Retrieve active loans. |
| `GET` | `/members/{member_id}/history` | Retrieve loan history. |

### Borrow Request

```json
{
  "member_id": "member-001",
  "copy_id": "copy-001"
}
```

### Borrow Response

```json
{
  "loan_id": "loan-001",
  "member_id": "member-001",
  "copy_id": "copy-001",
  "status": "ACTIVE",
  "borrowed_at": "2026-12-22T10:00:00Z",
  "due_at": "2027-01-05T10:00:00Z"
}
```

## Exception Handling

| Exception | Description |
|---|---|
| `BookNotFoundException` | Requested book does not exist. |
| `DuplicateISBNException` | ISBN already exists. |
| `CopyNotFoundException` | Requested physical copy does not exist. |
| `DuplicateBarcodeException` | Barcode already exists. |
| `CopyUnavailableException` | Physical copy is already borrowed. |
| `MemberNotFoundException` | Member does not exist. |
| `DuplicateMemberEmailException` | Member email already exists. |
| `MemberInactiveException` | Member is not active. |
| `BorrowingLimitExceededException` | Member has reached the borrowing limit. |
| `LoanNotFoundException` | Loan does not exist. |
| `LoanAlreadyReturnedException` | Loan has already been returned. |
| `UnsupportedMembershipTypeException` | No borrowing policy exists for the membership type. |

Suggested HTTP mapping:

| HTTP Status | Meaning |
|---|---|
| `400` | Invalid business operation. |
| `404` | Requested resource not found. |
| `409` | Duplicate resource or state conflict. |
| `422` | Invalid request data. |
| `500` | Unexpected internal error. |

## Project Structure

```text
library-management/
│
├── app/
│   ├── main.py
│   │
│   ├── domain/
│   │   ├── entities/
│   │   │   ├── book.py
│   │   │   ├── book_copy.py
│   │   │   ├── member.py
│   │   │   └── loan.py
│   │   │
│   │   ├── enums/
│   │   │   ├── copy_status.py
│   │   │   ├── loan_status.py
│   │   │   ├── member_status.py
│   │   │   └── membership_type.py
│   │   │
│   │   └── exceptions/
│   │       ├── domain_exceptions.py
│   │       └── borrowing_exceptions.py
│   │
│   ├── application/
│   │   ├── services/
│   │   │   ├── book_service.py
│   │   │   ├── member_service.py
│   │   │   ├── borrow_service.py
│   │   │   └── return_service.py
│   │   │
│   │   ├── policies/
│   │   │   ├── borrowing_policy.py
│   │   │   ├── student_policy.py
│   │   │   └── faculty_policy.py
│   │   │
│   │   └── factories/
│   │       └── borrowing_policy_factory.py
│   │
│   ├── infrastructure/
│   │   ├── repositories/
│   │   │   ├── book_repository.py
│   │   │   ├── member_repository.py
│   │   │   └── loan_repository.py
│   │   │
│   │   └── database/
│   │       ├── connection.py
│   │       ├── models.py
│   │       └── transaction.py
│   │
│   ├── api/
│   │   ├── routes/
│   │   │   ├── books.py
│   │   │   ├── members.py
│   │   │   ├── borrow.py
│   │   │   └── returns.py
│   │   │
│   │   └── schemas/
│   │       ├── book_schema.py
│   │       ├── member_schema.py
│   │       └── loan_schema.py
│   │
│   └── dependencies/
│       └── container.py
│
├── tests/
│   ├── unit/
│   │   ├── test_book.py
│   │   ├── test_book_copy.py
│   │   ├── test_member.py
│   │   ├── test_loan.py
│   │   ├── test_borrow_service.py
│   │   └── test_return_service.py
│   │
│   ├── integration/
│   │   ├── test_repositories.py
│   │   └── test_transactions.py
│   │
│   └── api/
│       └── test_library_api.py
│
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Testing Strategy

Testing framework: `pytest`.

### Entity Unit Tests

| Test Case | Expected Result |
|---|---|
| Create valid book | Success. |
| Create book without ISBN | Validation error. |
| Create book without title | Validation error. |
| Update valid book metadata | Success. |
| Create physical copy | Success. |
| Mark available copy borrowed | Success. |
| Mark borrowed copy borrowed again | Error. |
| Return borrowed copy | Available. |
| Create valid member | Success. |
| Deactivate member | Inactive. |
| Close active loan | Returned. |
| Close returned loan again | Error. |
| Check active loan overdue | Correct boolean result. |

### BorrowService Tests

| Test Case | Expected Result |
|---|---|
| Active student borrows available copy | Success. |
| Active faculty borrows available copy | Success. |
| Inactive member attempts borrowing | Rejected. |
| Unknown member attempts borrowing | Rejected. |
| Unknown copy attempts borrowing | Rejected. |
| Borrow unavailable copy | Rejected. |
| Student exceeds borrowing limit | Rejected. |
| Faculty reaches borrowing limit | Rejected. |
| Unsupported membership type | Rejected. |
| Two members borrow the same copy concurrently | Only one succeeds. |

### ReturnService Tests

| Test Case | Expected Result |
|---|---|
| Return active loan | Success. |
| Return nonexistent loan | Rejected. |
| Return already returned loan | Rejected. |
| Return updates loan status | Returned. |
| Return updates copy status | Available. |
| Failure during return transaction | All changes rolled back. |

### Integration Tests

- PostgreSQL connectivity.
- Foreign key constraints.
- Unique ISBN constraint.
- Unique barcode constraint.
- Unique member email constraint.
- Partial unique index for active loans.
- Transaction rollback.
- Concurrent borrowing requests.
- Repository persistence and retrieval.

## Design Principles and Patterns Summary

| Principle / Pattern | Application |
|---|---|
| Single Responsibility Principle | Separate catalogue, inventory, membership, loan, and service responsibilities. |
| Open/Closed Principle | Add borrowing policies through new implementations. |
| Liskov Substitution Principle | Concrete borrowing policies honour the same policy contract. |
| Interface Segregation Principle | Use focused repository interfaces. |
| Dependency Inversion Principle | Services depend on repository abstractions. |
| Strategy Pattern | Different membership borrowing rules. |
| Factory Pattern | Centralized borrowing-policy creation. |
| Repository Pattern | Persistence abstraction. |
| Service Layer Pattern | Coordinates application use cases. |
| Dependency Injection | Supplies service dependencies externally. |

## Future Scope

- Book reservation and waiting lists.
- Fine calculation and payment.
- Multiple library branches.
- Digital book lending.
- Notifications and reminders.
- Membership renewal.
- Book recommendations.
- Library analytics and reporting.

## Interview Preparation Questions

1. Why are `Book` and `BookCopy` separate entities?
2. Why does a loan reference a physical copy instead of the catalogue book?
3. Why is Strategy Pattern suitable for borrowing policies?
4. What is the difference between Strategy Pattern and Factory Pattern?
5. Why should repository interfaces be separate?
6. How does Dependency Inversion apply to `BorrowService`?
7. How do you prevent two members from borrowing the same copy?
8. Why are transactions required for borrowing and returning?
9. How would you add a reservation system?
10. How would you add fine calculation without modifying `BorrowService`?
11. How would you support multiple library branches?
12. What would change if the system had millions of catalogue records?

## Implementation Roadmap

The implementation follows the same bottom-up process used in the Parking Lot LLD exercise.

- [ ] Step 1 — Book
- [ ] Step 2 — BookCopy
- [ ] Step 3 — Member
- [ ] Step 4 — Loan
- [ ] Step 5 — BorrowingPolicy
- [ ] Step 6 — BorrowingPolicyFactory
- [ ] Step 7 — Repository interfaces
- [ ] Step 8 — BookService
- [ ] Step 9 — MemberService
- [ ] Step 10 — BorrowService
- [ ] Step 11 — ReturnService
- [ ] Database implementation
- [ ] API implementation
- [ ] Unit and integration tests
- [ ] Final design review

## Current Development Status

**Project:** Library Management System

**Day:** 2

**Current Phase:** Domain modelling

**Current Step:** Step 1 — Book

**Next action:** Finalize the `Book` class responsibility, attributes, methods, invariants, and UML before implementation.

---

**Development rule:** Introduce one class at a time. Define its responsibility and design decisions, update its individual UML and combined UML, then implement and test it before moving to the next class.
