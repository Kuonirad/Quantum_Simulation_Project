import numpy as np
import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")
from fastapi.testclient import TestClient

from backend.app.main import app


@pytest.mark.parametrize(
    ("potential", "expected"), [("harmonic", 0.5), ("square_well", np.pi**2 / 2)]
)
def test_energy_and_orbital(potential, expected):
    with TestClient(app) as client:
        response = client.post("/simulate", json={"potential": potential, "particles": 3})
    assert response.status_code == 200
    result = response.json()
    assert result["single_particle_energy"] == pytest.approx(expected, abs=0.0001)
    assert result["energy"] == pytest.approx(3 * result["single_particle_energy"])
    dx = result["x"][1] - result["x"][0]
    assert len(result["x"]) == len(result["wavefunction"]) == 401
    assert np.sum(np.square(result["wavefunction"])) * dx == pytest.approx(1.0)


@pytest.mark.parametrize(
    "changes",
    [
        {"particles": 0},
        {"particles": 101},
        {"particles": True},
        {"particles": "2"},
        {"particles": 1.5},
        {"potential": "other"},
        {"noise": 0.1},
    ],
)
def test_invalid_request(changes):
    with TestClient(app) as client:
        result = client.post("/simulate", json={"particles": 1, "potential": "harmonic", **changes})
    assert result.status_code == 422
