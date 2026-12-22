from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.infrastructure.database.models import Book, BookCopy


class BookRepository:
    def __init__(self, db: Session):
        self.db = db

    def list(self) -> list[Book]:
        return list(self.db.scalars(select(Book).order_by(Book.title)))

    def find_by_id(self, book_id: UUID) -> Book | None:
        return self.db.get(Book, book_id)

    def find_by_isbn(self, isbn: str) -> Book | None:
        return self.db.scalar(select(Book).where(Book.isbn == isbn))

    def add(self, book: Book) -> Book:
        self.db.add(book)
        self.db.commit()
        self.db.refresh(book)
        return book

    def add_copy(self, copy: BookCopy) -> BookCopy:
        self.db.add(copy)
        self.db.commit()
        self.db.refresh(copy)
        return copy

    def find_copy_by_id(self, copy_id: UUID) -> BookCopy | None:
        return self.db.get(BookCopy, copy_id)