export type ParkingSpot = {
  spotId: number;
  spotNumber: number;
  floorId: number;
  isOccupied: boolean;
};

export type ActiveSession = {
  sessionId: number;
  registrationNumber: string;
  spotId: number;
  entryTime: string;
};

export type ParkingTicket = {
  ticket_id: string;
  session_id: number;
  registration_number: string;
  spot_id: number;
  issued_at: string;
};

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`/api${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...init?.headers,
    },
  });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.detail ?? `Request failed (${response.status})`);
  }
  return response.json() as Promise<T>;
}

export const parkingApi = {
  spots: () => request<ParkingSpot[]>("/parking/spots"),
  sessions: () => request<ActiveSession[]>("/parking/sessions"),
  enter: (registrationNumber: string) =>
    request<ParkingTicket>("/parking/enter", {
      method: "POST",
      body: JSON.stringify({ registration_number: registrationNumber }),
    }),
  exit: (ticketId: string) =>
    request<{ ticket_id: string; fee: string }>("/parking/exit", {
      method: "POST",
      body: JSON.stringify({ ticket_id: ticketId }),
    }),
};
