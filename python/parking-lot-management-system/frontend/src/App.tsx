import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FormEvent, useMemo, useState } from "react";

import { ActiveSession, parkingApi, ParkingSpot } from "./api";

export default function App() {
  const queryClient = useQueryClient();
  const [registrationNumber, setRegistrationNumber] = useState("");
  const [ticketId, setTicketId] = useState("");
  const [message, setMessage] = useState("");

  const spotsQuery = useQuery({
    queryKey: ["parking-spots"],
    queryFn: parkingApi.spots,
  });
  const sessionsQuery = useQuery({
    queryKey: ["active-sessions"],
    queryFn: parkingApi.sessions,
  });

  const enterMutation = useMutation({
    mutationFn: parkingApi.enter,
    onSuccess: (ticket) => {
      setTicketId(ticket.ticket_id);
      setMessage(`Entered: ${ticket.registration_number} — ticket ${ticket.ticket_id}`);
      void queryClient.invalidateQueries({ queryKey: ["parking-spots"] });
      void queryClient.invalidateQueries({ queryKey: ["active-sessions"] });
    },
    onError: (error) => setMessage(error.message),
  });

  const exitMutation = useMutation({
    mutationFn: parkingApi.exit,
    onSuccess: (result) => {
      setMessage(`Exit complete — fee ${result.fee}`);
      setTicketId("");
      void queryClient.invalidateQueries({ queryKey: ["parking-spots"] });
      void queryClient.invalidateQueries({ queryKey: ["active-sessions"] });
    },
    onError: (error) => setMessage(error.message),
  });

  const activeBySpot = useMemo(
    () =>
      new Map(
        (sessionsQuery.data ?? []).map((session) => [session.spotId, session]),
      ),
    [sessionsQuery.data],
  );

  const floors = useMemo(() => {
    const grouped = new Map<number, ParkingSpot[]>();
    for (const spot of spotsQuery.data ?? []) {
      const floorSpots = grouped.get(spot.floorId) ?? [];
      floorSpots.push(spot);
      grouped.set(spot.floorId, floorSpots);
    }
    return [...grouped.entries()].sort(([left], [right]) => left - right);
  }, [spotsQuery.data]);

  function handleEnter(event: FormEvent) {
    event.preventDefault();
    if (registrationNumber.trim()) {
      enterMutation.mutate(registrationNumber.trim());
    }
  }

  return (
    <main>
      <header>
        <div>
          <p className="eyebrow">Live operations</p>
          <h1>Parking Lot</h1>
        </div>
        <div className="status">
          <span className={spotsQuery.isError ? "dot error" : "dot"} />
          {spotsQuery.isError ? "API offline" : "API connected"}
        </div>
      </header>

      <section className="controls">
        <form onSubmit={handleEnter}>
          <label htmlFor="registration">Vehicle registration</label>
          <div className="entry-row">
            <input
              id="registration"
              value={registrationNumber}
              onChange={(event) => setRegistrationNumber(event.target.value)}
              placeholder="ABC-101"
              disabled={enterMutation.isPending}
            />
            <button type="submit" disabled={enterMutation.isPending}>
              {enterMutation.isPending ? "Parking..." : "Park vehicle"}
            </button>
          </div>
        </form>

        <div className="exit-control">
          <label htmlFor="ticket">Ticket ID</label>
          <div className="entry-row">
            <input
              id="ticket"
              value={ticketId}
              onChange={(event) => setTicketId(event.target.value)}
              placeholder="Paste ticket UUID"
              disabled={exitMutation.isPending}
            />
            <button
              className="exit"
              type="button"
              disabled={!ticketId || exitMutation.isPending}
              onClick={() => exitMutation.mutate(ticketId)}
            >
              {exitMutation.isPending ? "Exiting..." : "Exit vehicle"}
            </button>
          </div>
        </div>
      </section>

      {message && <div className="message">{message}</div>}

      <section className="lot">
        {spotsQuery.isLoading && <p>Loading parking lot...</p>}
        {floors.map(([floorId, spots]) => (
          <div className="floor" key={floorId}>
            <div className="floor-title">
              <h2>Floor {floorId}</h2>
              <span>{spots.filter((spot) => spot.isOccupied).length}/{spots.length} occupied</span>
            </div>
            <div className="spots">
              {spots.map((spot) => {
                const session = activeBySpot.get(spot.spotId) as
                  | ActiveSession
                  | undefined;
                return (
                  <article
                    className={`spot ${spot.isOccupied ? "occupied" : "available"}`}
                    key={spot.spotId}
                  >
                    <div className="spot-number">S-{spot.spotNumber.toString().padStart(2, "0")}</div>
                    {session ? (
                      <>
                        <div className="vehicle">🚗 {session.registrationNumber}</div>
                        <small>Session #{session.sessionId}</small>
                      </>
                    ) : (
                      <div className="available-label">Available</div>
                    )}
                  </article>
                );
              })}
            </div>
          </div>
        ))}
      </section>
    </main>
  );
}
