# Ground-state explorer

Start the API in the repository root with an activated Python environment.

```bash
python -m pip install -e ".[web]"
python -m uvicorn quantum_simulation.api:app --host 127.0.0.1 --port 8000
```

In a separate terminal, use Node.js 24.15 or a newer 24.x release and run the following from this directory.

```bash
npm ci
npm start
```

Open the local URL printed by Vite. The development server proxies `POST /simulate`
to the API. For a static build, route that path to the same API on the serving origin.
Run `npm test` for the UI tests and `npm run build` for type checking and bundling.

The request accepts an integer `particles` from 1 to 100 and a `potential` of
`harmonic` or `square_well`. The API returns `x`, the normalized single-particle
`wavefunction`, `single_particle_energy` and total `energy`. The particle count
multiplies the energy because all particles occupy the same noninteracting orbital.
The graph always displays one particle's probability density.
