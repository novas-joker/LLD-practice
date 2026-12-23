import { CSSProperties, FormEvent, useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { elevatorApi, Elevator, HallRequest } from "./api";

function formatFloor(floor: number): string {
  return floor === 0 ? "G" : floor < 0 ? `B${Math.abs(floor)}` : String(floor);
}

export default function App() {
  const queryClient = useQueryClient();
  const [selectedElevator, setSelectedElevator] = useState("");
  const [destinationFloor, setDestinationFloor] = useState("");
  const [hallFloor, setHallFloor] = useState("0");
  const [message, setMessage] = useState("");

  const health = useQuery({ queryKey: ["health"], queryFn: elevatorApi.health, refetchInterval: 5000 });
  const dbHealth = useQuery({ queryKey: ["db-health"], queryFn: elevatorApi.dbHealth, refetchInterval: 5000 });
  const buildings = useQuery({ queryKey: ["buildings"], queryFn: elevatorApi.buildings });
  const building = buildings.data?.[0];

  const elevators = useQuery({
    queryKey: ["elevators", building?.id],
    queryFn: () => elevatorApi.elevators(building!.id),
    enabled: Boolean(building?.id),
    refetchInterval: 300,
  });
  const requests = useQuery({
    queryKey: ["requests", building?.id],
    queryFn: () => elevatorApi.requests(building!.id),
    enabled: Boolean(building?.id),
    refetchInterval: 300,
  });

  const elevatorList = elevators.data ?? [];
  const activeElevator = elevatorList.find((elevator) => elevator.id === selectedElevator) ?? elevatorList[0];
  const floors = useMemo(() => {
    if (!building) return [];
    return Array.from(
      { length: building.maxFloor - building.minFloor + 1 },
      (_, index) => building.maxFloor - index,
    );
  }, [building]);

  function refreshAll() {
    void queryClient.invalidateQueries({ queryKey: ["elevators"] });
    void queryClient.invalidateQueries({ queryKey: ["requests"] });
  }

  const hallMutation = useMutation({
    mutationFn: ({ floor, direction }: { floor: number; direction: "UP" | "DOWN" }) =>
      elevatorApi.createHallRequest(building!.id, floor, direction),
    onSuccess: (request) => {
      setMessage(`Hall request ${request.status.toLowerCase()}${request.assignedElevatorId ? " and assigned" : ""}`);
      refreshAll();
    },
    onError: (error: Error) => setMessage(error.message),
  });

  const destinationMutation = useMutation({
    mutationFn: ({ elevatorId, floor }: { elevatorId: string; floor: number }) =>
      elevatorApi.createDestination(elevatorId, floor),
    onSuccess: () => {
      setMessage("Destination added");
      refreshAll();
    },
    onError: (error: Error) => setMessage(error.message),
  });

  const controlMutation = useMutation({
    mutationFn: (elevatorId: string) => elevatorApi.controlStep(elevatorId),
    onSuccess: (result) => {
      setMessage(result.action.replaceAll("_", " ").toLowerCase());
      refreshAll();
    },
    onError: (error: Error) => setMessage(error.message),
  });

  const unavailableMutation = useMutation({
    mutationFn: (elevatorId: string) => elevatorApi.outOfService(elevatorId),
    onSuccess: () => {
      setMessage("Elevator marked out of service");
      refreshAll();
    },
    onError: (error: Error) => setMessage(error.message),
  });

  function handleDestinationSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!activeElevator || !destinationFloor) return;
    destinationMutation.mutate({
      elevatorId: activeElevator.id,
      floor: Number(destinationFloor),
    });
  }

  const hallRequests = requests.data?.hallRequests ?? [];
  const destinationRequests = requests.data?.destinationRequests ?? [];
  const pendingRequests = hallRequests.filter((request: HallRequest) => request.status !== "COMPLETED");

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark">EM</span>
          <div><strong>{building?.name ?? "Elevator"}</strong><small>2D Control Room</small></div>
        </div>

        <section className="control-panel">
          <p className="eyebrow">Hall call</p>
          <label>
            Floor
            <select value={hallFloor} onChange={(event) => setHallFloor(event.target.value)}>
              {floors.map((floor) => <option key={floor} value={floor}>{formatFloor(floor)}</option>)}
            </select>
          </label>
          <div className="button-row">
            <button
              disabled={!building || Number(hallFloor) === building?.maxFloor}
              onClick={() => hallMutation.mutate({ floor: Number(hallFloor), direction: "UP" })}
            >
              ↑ UP
            </button>
            <button
              disabled={!building || Number(hallFloor) === building?.minFloor}
              onClick={() => hallMutation.mutate({ floor: Number(hallFloor), direction: "DOWN" })}
            >
              ↓ DOWN
            </button>
          </div>
        </section>

        <section className="control-panel">
          <p className="eyebrow">Inside elevator</p>
          <label>
            Elevator
            <select value={activeElevator?.id ?? ""} onChange={(event) => setSelectedElevator(event.target.value)}>
              {elevatorList.map((elevator, index) => (
                <option key={elevator.id} value={elevator.id}>Lift {index + 1}</option>
              ))}
            </select>
          </label>
          <form onSubmit={handleDestinationSubmit}>
            <label>
              Destination
              <select value={destinationFloor} onChange={(event) => setDestinationFloor(event.target.value)}>
                <option value="">Select floor</option>
                {floors.map((floor) => <option key={floor} value={floor}>{formatFloor(floor)}</option>)}
              </select>
            </label>
            <button type="submit" disabled={!activeElevator || !destinationFloor}>Send destination</button>
          </form>
        </section>

        <div className="health">
          <span className={`health-dot ${dbHealth.isError ? "offline" : ""}`} />
          <div>
            <strong>{dbHealth.data?.status === "connected" ? "Database connected" : "Database unavailable"}</strong>
            <small>{health.data?.status === "ok" ? "API operational" : "API unavailable"}</small>
          </div>
        </div>
      </aside>

      <section className="workspace">
        <header>
          <div>
            <p className="eyebrow">Live building simulation</p>
            <h1>Elevator Bank</h1>
          </div>
          {message && <button className="message" onClick={() => setMessage("")}>{message} ×</button>}
        </header>

        <div className="simulator-layout">
          <div className="building" style={{ "--floor-count": floors.length } as CSSProperties}>
            <div className="floor-grid">
              {floors.map((floor) => (
                <div className="floor-row" key={floor}>
                  <span className="floor-label">{formatFloor(floor)}</span>
                  <div className="floor-line" />
                </div>
              ))}
            </div>
            <div className="shafts">
              {elevatorList.map((elevator, index) => {
                const floorRange = (building?.maxFloor ?? 12) - (building?.minFloor ?? 0);
                const position = floorRange === 0 ? 50 : ((elevator.currentFloor - (building?.minFloor ?? 0)) / floorRange) * 100;
                return (
                  <div className="shaft" key={elevator.id}>
                    <button
                      className={`lift ${elevator.status !== "ACTIVE" ? "unavailable" : ""} ${elevator.doorState === "OPEN" ? "door-open" : ""}`}
                      style={{ bottom: `calc(${position}% - 31px)` }}
                      onClick={() => setSelectedElevator(elevator.id)}
                      title={`Lift ${index + 1}: ${elevator.status}`}
                    >
                      <span>{elevator.doorState === "OPEN" ? "◧ ◨" : "▰"}</span>
                      <strong>{formatFloor(elevator.currentFloor)}</strong>
                    </button>
                    <small className="shaft-label">L{index + 1}</small>
                  </div>
                );
              })}
            </div>
          </div>

          <aside className="status-panel">
            <h2>Car status</h2>
            {activeElevator ? (
              <>
                <div className="car-status">
                  <div><span>Floor</span><strong>{formatFloor(activeElevator.currentFloor)}</strong></div>
                  <div><span>Direction</span><strong>{activeElevator.direction}</strong></div>
                  <div><span>Door</span><strong>{activeElevator.doorState}</strong></div>
                  <div><span>Status</span><strong>{activeElevator.status}</strong></div>
                </div>
                <button
                  className="primary"
                  onClick={() => controlMutation.mutate(activeElevator.id)}
                  disabled={activeElevator.status !== "ACTIVE"}
                >
                  Advance control step
                </button>
                <button
                  className="danger"
                  onClick={() => unavailableMutation.mutate(activeElevator.id)}
                  disabled={activeElevator.status !== "ACTIVE"}
                >
                  Mark out of service
                </button>
              </>
            ) : <p>Loading elevators...</p>}

            <div className="request-list">
              <h3>Outstanding calls</h3>
              {pendingRequests.length === 0 && <p>No pending hall calls.</p>}
              {pendingRequests.map((request) => (
                <div className="request-row" key={request.id}>
                  <span>{formatFloor(request.sourceFloor)}</span>
                  <strong>{request.direction}</strong>
                  <small>{request.status}</small>
                </div>
              ))}
              {destinationRequests.filter((request) => request.status !== "COMPLETED").map((request) => (
                <div className="request-row destination" key={request.id}>
                  <span>{formatFloor(request.destinationFloor)}</span>
                  <strong>DEST</strong>
                  <small>{request.status}</small>
                </div>
              ))}
            </div>
          </aside>
        </div>
      </section>
    </main>
  );
}
