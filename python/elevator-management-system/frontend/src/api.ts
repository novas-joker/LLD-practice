export type Building = {
  id: string;
  name: string;
  minFloor: number;
  maxFloor: number;
};

export type Elevator = {
  id: string;
  buildingId: string;
  currentFloor: number;
  direction: "UP" | "DOWN" | "IDLE";
  doorState: "OPEN" | "CLOSED";
  status: "ACTIVE" | "OUT_OF_SERVICE" | "MAINTENANCE";
};

export type HallRequest = {
  id: string;
  sourceFloor: number;
  direction: "UP" | "DOWN";
  status: string;
  assignedElevatorId?: string | null;
};

export type DestinationRequest = {
  id: string;
  elevatorId: string;
  destinationFloor: number;
  status: string;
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

export const elevatorApi = {
  health: () => request<{ status: string }>("/api/health"),
  dbHealth: () => request<{ status: string }>("/api/health/db"),
  buildings: () => request<Building[]>("/buildings"),
  building: (id: string) => request<Building>(`/buildings/${id}`),
  elevators: (buildingId: string) => request<Elevator[]>(`/buildings/${buildingId}/elevators`),
  requests: (buildingId: string) =>
    request<{ hallRequests: HallRequest[]; destinationRequests: DestinationRequest[] }>(
      `/buildings/${buildingId}/requests`,
    ),
  createHallRequest: (buildingId: string, sourceFloor: number, direction: "UP" | "DOWN") =>
    request<HallRequest>(`/buildings/${buildingId}/hall-requests`, {
      method: "POST",
      body: JSON.stringify({ source_floor: sourceFloor, direction }),
    }),
  createDestination: (elevatorId: string, destinationFloor: number) =>
    request<DestinationRequest>(`/elevators/${elevatorId}/destinations`, {
      method: "POST",
      body: JSON.stringify({ destination_floor: destinationFloor }),
    }),
  controlStep: (elevatorId: string) =>
    request<{ action: string; elevator: Elevator }>(`/elevators/${elevatorId}/control-step`, {
      method: "POST",
    }),
  outOfService: (elevatorId: string) =>
    request<Elevator>(`/elevators/${elevatorId}/out-of-service`, { method: "POST" }),
};
