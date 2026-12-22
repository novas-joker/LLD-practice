from sqlalchemy import select

from app.infrastructure.database.connection import SessionLocal
from app.infrastructure.database.models import Book, BookCopy, Member


def seed_database() -> None:
    db = SessionLocal()
    try:
        if db.scalar(select(Book).limit(1)) is None:
            catalogue = [
                ("9780131103627", "The C Programming Language", "Brian W. Kernighan", "Programming", "Prentice Hall", 1988),
                ("9780262033848", "Introduction to Algorithms", "Thomas H. Cormen", "Computer Science", "MIT Press", 2009),
                ("9780201633610", "Design Patterns", "Erich Gamma", "Software Engineering", "Addison-Wesley", 1994),
            ]
            for index, (isbn, title, author, category, publisher, year) in enumerate(catalogue, start=1):
                book = Book(
                    isbn=isbn,
                    title=title,
                    author=author,
                    category=category,
                    publisher=publisher,
                    publication_year=year,
                )
                db.add(book)
                db.flush()
                db.add(BookCopy(book_id=book.id, barcode=f"LIB-{index:04d}-A", status="AVAILABLE", location=f"Shelf {index}A"))
                db.add(BookCopy(book_id=book.id, barcode=f"LIB-{index:04d}-B", status="AVAILABLE", location=f"Shelf {index}B"))

        if db.scalar(select(Member).limit(1)) is None:
            db.add_all([
                Member(name="Asha Rao", email="asha@example.com", membership_type="STUDENT", status="ACTIVE"),
                Member(name="Dr. John Smith", email="john@example.com", membership_type="FACULTY", status="ACTIVE"),
                Member(name="Inactive Member", email="inactive@example.com", membership_type="STUDENT", status="INACTIVE"),
            ])
        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
