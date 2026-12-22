export type Book = {
  id: string;
  isbn: string;
  title: string;
  author: string;
  category?: string;
  publisher?: string;
  publicationYear?: number;
};

export type BookCopy = {
  id: string;
  bookId: string;
  barcode: string;
  status: "AVAILABLE" | "BORROWED";
  location?: string;
};

export type Member = {
  id: string;
  name: string;
  email: string;
  membershipType: "STUDENT" | "FACULTY";
  status: "ACTIVE" | "INACTIVE";
};

export type Loan = {
  id: string;
  memberId: string;
  copyId: string;
  borrowedAt: string;
  dueAt: string;
  returnedAt?: string;
  status: "ACTIVE" | "RETURNED";
  overdue: boolean;
};

async function request<T>(url: string, options?: RequestInit): Promise<T> {
  const response = await fetch(url, {
    ...options,
    headers: { "Content-Type": "application/json", ...options?.headers },
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(typeof body.detail === "string" ? body.detail : "Request failed");
  }
  return response.json();
}

export const libraryApi = {
  health: () => request<{ status: string }>("/api/health"),
  dbHealth: () => request<{ status: string }>("/api/health/db"),
  books: () => request<Book[]>("/api/books"),
  searchBooks: (q: string) =>
    request<Book[]>(`/api/books/search?q=${encodeURIComponent(q)}`),
  getBook: (id: string) =>
    request<Book & { copies: Omit<BookCopy, "bookId">[] }>(`/api/books/${id}`),
  createBook: (book: Omit<Book, "id">) =>
    request<Book>("/api/books", { method: "POST", body: JSON.stringify(book) }),
  createCopy: (bookId: string, copy: { barcode: string; location?: string }) =>
    request<BookCopy>(`/api/books/${bookId}/copies`, {
      method: "POST",
      body: JSON.stringify(copy),
    }),
  copies: () => request<BookCopy[]>("/api/copies"),
  members: () => request<Member[]>("/api/members"),
  createMember: (member: { name: string; email: string; membership_type: string }) =>
    request<Member>("/api/members", { method: "POST", body: JSON.stringify(member) }),
  loans: () => request<Loan[]>("/api/loans"),
  borrow: (member_id: string, copy_id: string) =>
    request<Loan>("/api/loans/borrow", {
      method: "POST",
      body: JSON.stringify({ member_id, copy_id }),
    }),
  returnLoan: (loanId: string) =>
    request<Loan>(`/api/loans/${loanId}/return`, { method: "POST" }),
};
