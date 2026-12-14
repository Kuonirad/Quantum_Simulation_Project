"""Local web API for a noninteracting product of identical 1D ground states."""

from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict, Field

from .spectrum import Potential, ground_state


class SimulationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    particles: int = Field(ge=1, le=100)
    potential: Potential


class SimulationResponse(BaseModel):
    energy: float
    single_particle_energy: float
    x: list[float]
    wavefunction: list[float]


app = FastAPI(title="Quantum Simulation Project")


@app.post("/simulate")
def simulate(request: SimulationRequest) -> SimulationResponse:
    """Return total energy and the normalized single-particle orbital."""
    solution = ground_state(request.potential)
    return SimulationResponse(
        energy=request.particles * solution.energy,
        single_particle_energy=solution.energy,
        x=solution.x.tolist(),
        wavefunction=solution.wavefunction.tolist(),
    )
