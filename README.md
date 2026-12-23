# LLD Practice

A collection of Low-Level Design practice problems implemented incrementally, with an interview-oriented approach.

## LLD Workflow

For every problem, follow this sequence:

1. **Requirements:** Research the problem and write concise, interview-ready functional requirements and business rules.
2. **UML design:** Identify classes and responsibilities bottom-up. Draw and document the UML incrementally.
3. **Project structure:** Decide the folders, modules, dependencies, and configuration after the design is established.
4. **Implementation:** Implement the approved UML one component at a time.
5. **Testing and review:** Test components and end-to-end behaviour, then review the design for clarity and appropriate OOP principles.

The README inside each project is the source of truth for that project's requirements, design progress, and implementation status.

## Projects

| Project | Description | Status |
|---|---|---|
| [Parking Lot Management System](./python/parking-lot-management-system/README.md) | Interview-level parking lot design with vehicle entry, spot allocation, tickets, fee calculation, and spot release. | Requirements documented; UML in progress |
| [Library Management System](./python/library-management-system/README.md) | Interview-level library design with book catalogue, physical copy management, member registration, borrowing policies, loan tracking, and book returns using SOLID principles and design patterns. | Requirements documented; UML in progress |
| [Elevator Management System](./python/elevator-management-system/README.md) | Interview-level elevator design with floor management, elevator state tracking, hall and destination requests, elevator scheduling, movement control, and request handling using SOLID principles and design patterns. | Requirements documented; UML completed |

## Working Principles

- Keep each design appropriate to the scope of an LLD interview.
- Prefer simple, correct object-oriented design over unnecessary complexity.
- Do not start implementation before the requirements and UML are agreed.
- Build bottom-up and review each component before moving forward.
- Keep project-specific dependencies and configuration isolated within each project.
- Update the relevant project README as the design evolves.
