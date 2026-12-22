from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.infrastructure.database.connection import engine, get_db
from app.infrastructure.database.models import Book, BookCopy, Loan, Member
from app.infrastructure.repositories.book_repository import BookRepository
from app.infrastructure.repositories.loan_repository import LoanRepository
from app.infrastructure.repositories.member_repository import MemberRepository

app = FastAPI(title="Library Management System")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class BookCreate(BaseModel):
    isbn: str
    title: str
    author: str
    category: str | None = None
    publisher: str | None = None
    publication_year: int | None = None


class MemberCreate(BaseModel):
    name: str
    email: str
    membership_type: str


class BorrowCreate(BaseModel):
    member_id: UUID
    copy_id: UUID


class CopyCreate(BaseModel):
    barcode: str
    location: str | None = None


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/health/db")
def database_health() -> dict[str, str]:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {"status": "connected"}
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Database unavailable: {exc}",
        ) from exc


@app.get("/api/books")
def list_books(db: Session = Depends(get_db)):
    return [
        {
            "id": str(book.id),
            "isbn": book.isbn,
            "title": book.title,
            "author": book.author,
            "category": book.category,
            "publisher": book.publisher,
            "publicationYear": book.publication_year,
        }
        for book in BookRepository(db).list()
    ]


@app.get("/api/books/search")
def search_books(q: str = "", db: Session = Depends(get_db)):
    term = f"%{q.strip()}%"
    books = db.scalars(
        select(Book)
        .where(
            (Book.title.ilike(term))
            | (Book.author.ilike(term))
            | (Book.isbn.ilike(term))
            | (Book.category.ilike(term))
        )
        .order_by(Book.title)
    ).all()
    return [
        {
            "id": str(book.id),
            "isbn": book.isbn,
            "title": book.title,
            "author": book.author,
            "category": book.category,
            "publisher": book.publisher,
            "publicationYear": book.publication_year,
        }
        for book in books
    ]


@app.get("/api/books/{book_id}")
def get_book(book_id: UUID, db: Session = Depends(get_db)):
    book = db.get(Book, book_id)
    if book is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Book not found")
    copies = db.scalars(
        select(BookCopy).where(BookCopy.book_id == book_id).order_by(BookCopy.barcode)
    ).all()
    return {
        "id": str(book.id),
        "isbn": book.isbn,
        "title": book.title,
        "author": book.author,
        "category": book.category,
        "publisher": book.publisher,
        "publicationYear": book.publication_year,
        "copies": [
            {"id": str(copy.id), "barcode": copy.barcode, "status": copy.status, "location": copy.location}
            for copy in copies
        ],
    }


@app.post("/api/books", status_code=status.HTTP_201_CREATED)
def create_book(request: BookCreate, db: Session = Depends(get_db)):
    repository = BookRepository(db)
    if repository.find_by_isbn(request.isbn):
        raise HTTPException(status.HTTP_409_CONFLICT, "ISBN already exists")
    book = repository.add(Book(**request.model_dump()))
    return {"id": str(book.id), "isbn": book.isbn, "title": book.title}


@app.post("/api/books/{book_id}/copies", status_code=status.HTTP_201_CREATED)
def create_copy(book_id: UUID, request: CopyCreate, db: Session = Depends(get_db)):
    if db.get(Book, book_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Book not found")
    if db.scalar(select(BookCopy).where(BookCopy.barcode == request.barcode)):
        raise HTTPException(status.HTTP_409_CONFLICT, "Barcode already exists")
    copy = BookCopy(
        book_id=book_id,
        barcode=request.barcode,
        location=request.location,
        status="AVAILABLE",
    )
    db.add(copy)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Copy could not be created") from exc
    db.refresh(copy)
    return {"id": str(copy.id), "barcode": copy.barcode, "status": copy.status, "location": copy.location}


@app.get("/api/copies")
def list_copies(db: Session = Depends(get_db)):
    copies = db.scalars(
        select(BookCopy).order_by(BookCopy.barcode)
    ).all()
    return [
        {
            "id": str(copy.id),
            "bookId": str(copy.book_id),
            "barcode": copy.barcode,
            "status": copy.status,
            "location": copy.location,
        }
        for copy in copies
    ]


@app.get("/api/members")
def list_members(db: Session = Depends(get_db)):
    return [
        {
            "id": str(member.id),
            "name": member.name,
            "email": member.email,
            "membershipType": member.membership_type,
            "status": member.status,
        }
        for member in MemberRepository(db).list()
    ]


@app.post("/api/members", status_code=status.HTTP_201_CREATED)
def create_member(request: MemberCreate, db: Session = Depends(get_db)):
    repository = MemberRepository(db)
    if repository.find_by_email(request.email):
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already exists")
    member = repository.add(
        Member(
            name=request.name,
            email=request.email,
            membership_type=request.membership_type.upper(),
            status="ACTIVE",
        )
    )
    return {"id": str(member.id), "name": member.name, "email": member.email}


@app.get("/api/members/{member_id}")
def get_member(member_id: UUID, db: Session = Depends(get_db)):
    member = db.get(Member, member_id)
    if member is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Member not found")
    active_loans = db.scalars(
        select(Loan).where(Loan.member_id == member_id, Loan.status == "ACTIVE")
    ).all()
    return {
        "id": str(member.id),
        "name": member.name,
        "email": member.email,
        "membershipType": member.membership_type,
        "status": member.status,
        "activeLoans": len(active_loans),
    }


@app.get("/api/members/{member_id}/loans")
def member_active_loans(member_id: UUID, db: Session = Depends(get_db)):
    if db.get(Member, member_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Member not found")
    loans = db.scalars(
        select(Loan)
        .where(Loan.member_id == member_id, Loan.status == "ACTIVE")
        .order_by(Loan.borrowed_at.desc())
    ).all()
    return [_loan_response(loan) for loan in loans]


@app.get("/api/members/{member_id}/history")
def member_history(member_id: UUID, db: Session = Depends(get_db)):
    if db.get(Member, member_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Member not found")
    loans = db.scalars(
        select(Loan).where(Loan.member_id == member_id).order_by(Loan.borrowed_at.desc())
    ).all()
    return [_loan_response(loan) for loan in loans]


@app.post("/api/loans/borrow", status_code=status.HTTP_201_CREATED)
def borrow(request: BorrowCreate, db: Session = Depends(get_db)):
    member_repository = MemberRepository(db)
    book_repository = BookRepository(db)
    loan_repository = LoanRepository(db)

    member = member_repository.find_by_id(request.member_id)
    if member is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Member not found")
    if member.status != "ACTIVE":
        raise HTTPException(status.HTTP_409_CONFLICT, "Member is inactive")

    copy = book_repository.find_copy_by_id(request.copy_id)
    if copy is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Book copy not found")
    if copy.status != "AVAILABLE":
        raise HTTPException(status.HTTP_409_CONFLICT, "Book copy is unavailable")

    limit = 5 if member.membership_type == "FACULTY" else 3
    if loan_repository.count_active_by_member(member.id) >= limit:
        raise HTTPException(status.HTTP_409_CONFLICT, "Borrowing limit reached")

    now = datetime.now(UTC)
    due_at = now + timedelta(days=30 if member.membership_type == "FACULTY" else 14)
    loan = Loan(member_id=member.id, copy_id=copy.id, borrowed_at=now, due_at=due_at, status="ACTIVE")
    copy.status = "BORROWED"
    db.add(loan)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Copy is already on loan") from exc
    db.refresh(loan)
    return _loan_response(loan)


@app.post("/api/loans/{loan_id}/return")
def return_loan(loan_id: UUID, db: Session = Depends(get_db)):
    loan_repository = LoanRepository(db)
    loan = loan_repository.find_by_id(loan_id)
    if loan is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Loan not found")
    if loan.status == "RETURNED":
        raise HTTPException(status.HTTP_409_CONFLICT, "Loan is already returned")
    copy = db.get(BookCopy, loan.copy_id)
    loan.status = "RETURNED"
    loan.returned_at = datetime.now(UTC)
    if copy:
        copy.status = "AVAILABLE"
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Loan could not be returned") from exc
    db.refresh(loan)
    return _loan_response(loan)


@app.get("/api/loans")
def list_loans(db: Session = Depends(get_db)):
    return [_loan_response(loan) for loan in LoanRepository(db).list()]


def _loan_response(loan: Loan) -> dict:
    now = datetime.now(UTC)
    is_overdue = loan.status == "ACTIVE" and loan.due_at < now
    return {
        "id": str(loan.id),
        "memberId": str(loan.member_id),
        "copyId": str(loan.copy_id),
        "borrowedAt": loan.borrowed_at.isoformat(),
        "dueAt": loan.due_at.isoformat(),
        "returnedAt": loan.returned_at.isoformat() if loan.returned_at else None,
        "status": loan.status,
        "overdue": is_overdue,
    }