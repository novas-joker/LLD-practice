import { FormEvent, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { libraryApi } from "./api";
import "./styles.css";

type Tab = "catalog" | "members" | "loans";

export default function App() {
  const queryClient = useQueryClient();
  const [tab, setTab] = useState<Tab>("catalog");
  const [search, setSearch] = useState("");
  const [selectedBook, setSelectedBook] = useState("");
  const [message, setMessage] = useState("");

  const health = useQuery({ queryKey: ["health"], queryFn: libraryApi.health });
  const dbHealth = useQuery({ queryKey: ["db-health"], queryFn: libraryApi.dbHealth });
  const books = useQuery({
    queryKey: ["books", search],
    queryFn: () => (search ? libraryApi.searchBooks(search) : libraryApi.books()),
  });
  const copies = useQuery({ queryKey: ["copies"], queryFn: libraryApi.copies });
  const members = useQuery({ queryKey: ["members"], queryFn: libraryApi.members });
  const loans = useQuery({ queryKey: ["loans"], queryFn: libraryApi.loans });
  const bookDetail = useQuery({
    queryKey: ["book", selectedBook],
    queryFn: () => libraryApi.getBook(selectedBook),
    enabled: Boolean(selectedBook),
  });

  function refreshLibrary() {
    void queryClient.invalidateQueries({ queryKey: ["books"] });
    void queryClient.invalidateQueries({ queryKey: ["copies"] });
    void queryClient.invalidateQueries({ queryKey: ["members"] });
    void queryClient.invalidateQueries({ queryKey: ["loans"] });
  }

  const createBook = useMutation({
    mutationFn: libraryApi.createBook,
    onSuccess: (book) => {
      setMessage(`Added ${book.title}`);
      refreshLibrary();
    },
    onError: (error: Error) => setMessage(error.message),
  });

  const createCopy = useMutation({
    mutationFn: ({ bookId, barcode, location }: { bookId: string; barcode: string; location: string }) =>
      libraryApi.createCopy(bookId, { barcode, location: location || undefined }),
    onSuccess: () => {
      setMessage("Physical copy added");
      refreshLibrary();
      if (selectedBook) void bookDetail.refetch();
    },
    onError: (error: Error) => setMessage(error.message),
  });

  const createMember = useMutation({
    mutationFn: libraryApi.createMember,
    onSuccess: (member) => {
      setMessage(`Registered ${member.name}`);
      refreshLibrary();
    },
    onError: (error: Error) => setMessage(error.message),
  });

  const borrow = useMutation({
    mutationFn: ({ memberId, copyId }: { memberId: string; copyId: string }) =>
      libraryApi.borrow(memberId, copyId),
    onSuccess: () => {
      setMessage("Book borrowed successfully");
      refreshLibrary();
    },
    onError: (error: Error) => setMessage(error.message),
  });

  const returnLoan = useMutation({
    mutationFn: libraryApi.returnLoan,
    onSuccess: () => {
      setMessage("Book returned successfully");
      refreshLibrary();
    },
    onError: (error: Error) => setMessage(error.message),
  });

  function handleBook(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    createBook.mutate({
      isbn: String(data.get("isbn")),
      title: String(data.get("title")),
      author: String(data.get("author")),
      category: String(data.get("category") || "") || undefined,
      publisher: String(data.get("publisher") || "") || undefined,
      publicationYear: data.get("publicationYear")
        ? Number(data.get("publicationYear"))
        : undefined,
    });
    event.currentTarget.reset();
  }

  function handleCopy(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    if (!selectedBook) {
      setMessage("Select a catalogue book first");
      return;
    }
    createCopy.mutate({
      bookId: selectedBook,
      barcode: String(data.get("barcode")),
      location: String(data.get("location") || ""),
    });
    event.currentTarget.reset();
  }

  function handleMember(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    createMember.mutate({
      name: String(data.get("name")),
      email: String(data.get("email")),
      membership_type: String(data.get("membershipType")),
    });
    event.currentTarget.reset();
  }

  const availableCopies = (copies.data ?? []).filter((copy) => copy.status === "AVAILABLE");
  const activeLoans = (loans.data ?? []).filter((loan) => loan.status === "ACTIVE");

  return (
    <main className="app-shell">
      <aside>
        <div className="brand">
          <span className="brand-mark">LM</span>
          <div>
            <strong>Library</strong>
            <small>Management</small>
          </div>
        </div>
        <nav>
          <button className={tab === "catalog" ? "active" : ""} onClick={() => setTab("catalog")}>Catalogue</button>
          <button className={tab === "members" ? "active" : ""} onClick={() => setTab("members")}>Members</button>
          <button className={tab === "loans" ? "active" : ""} onClick={() => setTab("loans")}>Loans</button>
        </nav>
        <div className="health">
          <span className={`health-dot ${dbHealth.isError ? "offline" : ""}`} />
          <div>
            <strong>{dbHealth.data?.status === "connected" ? "Database connected" : "Database unavailable"}</strong>
            <small>{health.data?.status === "ok" ? "API operational" : "API unavailable"}</small>
          </div>
        </div>
      </aside>

      <section className="content">
        <header>
          <div>
            <p className="eyebrow">Library workspace</p>
            <h1>{tab === "catalog" ? "Catalogue" : tab === "members" ? "Members" : "Loan desk"}</h1>
          </div>
          {message && <button className="message" onClick={() => setMessage("")}>{message} ×</button>}
        </header>

        {tab === "catalog" && (
          <>
            <div className="toolbar">
              <input
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder="Search title, author or ISBN"
              />
              <span>{books.data?.length ?? 0} titles</span>
            </div>
            <div className="catalog-grid">
              <div className="panel">
                <h2>Catalogue books</h2>
                {books.isLoading && <p>Loading...</p>}
                {books.data?.length === 0 && <p>No books found.</p>}
                <div className="book-list">
                  {books.data?.map((book) => (
                    <button
                      className={`book-card ${selectedBook === book.id ? "selected" : ""}`}
                      key={book.id}
                      onClick={() => setSelectedBook(book.id)}
                    >
                      <div className="book-spine" />
                      <div>
                        <strong>{book.title}</strong>
                        <small>{book.author}</small>
                        <span>{book.isbn}</span>
                      </div>
                    </button>
                  ))}
                </div>
              </div>

              <div className="side-stack">
                <form className="panel form-panel" onSubmit={handleBook}>
                  <h2>Add catalogue book</h2>
                  <label>Title<input name="title" required /></label>
                  <label>Author<input name="author" required /></label>
                  <label>ISBN<input name="isbn" required /></label>
                  <div className="form-row">
                    <label>Category<input name="category" /></label>
                    <label>Year<input name="publicationYear" type="number" /></label>
                  </div>
                  <label>Publisher<input name="publisher" /></label>
                  <button type="submit" disabled={createBook.isPending}>Add book</button>
                </form>

                <form className="panel form-panel" onSubmit={handleCopy}>
                  <h2>Add physical copy</h2>
                  <label>Catalogue book
                    <select value={selectedBook} onChange={(event) => setSelectedBook(event.target.value)}>
                      <option value="">Select a book</option>
                      {books.data?.map((book) => <option value={book.id} key={book.id}>{book.title}</option>)}
                    </select>
                  </label>
                  <label>Barcode<input name="barcode" required placeholder="LIB-0001-A" /></label>
                  <label>Location<input name="location" placeholder="Shelf 1A" /></label>
                  <button type="submit" disabled={createCopy.isPending}>Add copy</button>
                </form>
              </div>
            </div>
            {bookDetail.data && (
              <div className="panel copies-panel">
                <h2>{bookDetail.data.title} — physical copies</h2>
                <div className="copy-table">
                  {bookDetail.data.copies.map((copy) => (
                    <div key={copy.id}>
                      <span>{copy.barcode}</span>
                      <span>{copy.location || "No location"}</span>
                      <b className={copy.status === "AVAILABLE" ? "available" : "borrowed"}>{copy.status}</b>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </>
        )}

        {tab === "members" && (
          <div className="members-grid">
            <div className="panel">
              <h2>Registered members</h2>
              <div className="member-table">
                {members.data?.map((member) => (
                  <div key={member.id}>
                    <span className="avatar">{member.name.split(" ").map((part) => part[0]).join("").slice(0, 2)}</span>
                    <div><strong>{member.name}</strong><small>{member.email}</small></div>
                    <b>{member.membershipType}</b>
                    <span className={member.status === "ACTIVE" ? "available" : "borrowed"}>{member.status}</span>
                  </div>
                ))}
              </div>
            </div>
            <form className="panel form-panel" onSubmit={handleMember}>
              <h2>Register member</h2>
              <label>Full name<input name="name" required /></label>
              <label>Email<input name="email" type="email" required /></label>
              <label>Membership
                <select name="membershipType">
                  <option value="STUDENT">Student</option>
                  <option value="FACULTY">Faculty</option>
                </select>
              </label>
              <button type="submit" disabled={createMember.isPending}>Register member</button>
            </form>
          </div>
        )}

        {tab === "loans" && (
          <div className="loan-grid">
            <div className="side-stack">
              <form
                className="panel form-panel"
                onSubmit={(event) => {
                  event.preventDefault();
                  const data = new FormData(event.currentTarget);
                  borrow.mutate({ memberId: String(data.get("member")), copyId: String(data.get("copy")) });
                  event.currentTarget.reset();
                }}
              >
                <h2>Borrow a copy</h2>
                <label>Member
                  <select name="member" required>
                    <option value="">Select member</option>
                    {members.data?.filter((member) => member.status === "ACTIVE").map((member) =>
                      <option value={member.id} key={member.id}>{member.name}</option>
                    )}
                  </select>
                </label>
                <label>Available copy
                  <select name="copy" required>
                    <option value="">Select copy</option>
                    {availableCopies.map((copy) => <option value={copy.id} key={copy.id}>{copy.barcode}</option>)}
                  </select>
                </label>
                <button type="submit" disabled={borrow.isPending}>Borrow</button>
              </form>
            </div>
            <div className="panel">
              <div className="panel-heading">
                <h2>Active loans</h2>
                <span>{activeLoans.length}</span>
              </div>
              {activeLoans.length === 0 && <p className="empty">No active loans.</p>}
              <div className="loan-table">
                {activeLoans.map((loan) => {
                  const copy = (copies.data ?? []).find((item) => item.id === loan.copyId);
                  const member = (members.data ?? []).find((item) => item.id === loan.memberId);
                  return (
                    <div key={loan.id}>
                      <div>
                        <strong>{copy?.barcode ?? loan.copyId}</strong>
                        <small>{member?.name ?? loan.memberId}</small>
                      </div>
                      <span>Due {new Date(loan.dueAt).toLocaleDateString()}</span>
                      {loan.overdue && <b className="borrowed">OVERDUE</b>}
                      <button
                        onClick={() => returnLoan.mutate(loan.id)}
                        disabled={returnLoan.isPending}
                      >
                        Return
                      </button>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        )}
      </section>
    </main>
  );
}
