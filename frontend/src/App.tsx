import { type FormEvent, useState } from 'react';
import './App.css';

interface SimulationResult {
  energy: number;
  single_particle_energy: number;
  x: number[];
  wavefunction: number[];
}

function checkResult(data: SimulationResult) {
  const { energy, single_particle_energy, x, wavefunction } = data;
  if (!Number.isFinite(energy) || !Number.isFinite(single_particle_energy) ||
      !Array.isArray(x) || !Array.isArray(wavefunction) || x.length < 3 ||
      x.length !== wavefunction.length ||
      !x.every((v, i) => Number.isFinite(v) && (i === 0 || v > x[i - 1])) ||
      !wavefunction.every(v => Number.isFinite(v * v)) || !wavefunction.some(v => v !== 0)) {
    throw new Error('Invalid simulation response');
  }
  return data;
}

function DensityPlot({ x, wavefunction }: SimulationResult) {
  const density = wavefunction.map(value => value ** 2);
  const peak = Math.max(...density);
  const left = x[0];
  const right = x[x.length - 1];
  const points = x.map((v, i) =>
    [62 + 510 * (v - left) / (right - left), 220 - 190 * density[i] / peak].join(','),
  ).join(' ');

  return (
    <figure>
      <figcaption>Single-particle probability density · |ψ(x)|²</figcaption>
      <svg viewBox="0 0 600 280" role="img" aria-label="Probability density versus position">
        <defs>
          <linearGradient id="density" x2="0" y2="1">
            <stop stopColor="#078279" stopOpacity=".36" />
            <stop offset="1" stopColor="#078279" stopOpacity=".02" />
          </linearGradient>
        </defs>
        {[0, 0.5, 1].map(t => (
          <g key={t}>
            <line x1="62" x2="572" y1={220 - t * 190} y2={220 - t * 190} stroke="#ccd9d8" />
            <text x="53" y={225 - t * 190} textAnchor="end">{(peak * t).toFixed(3)}</text>
            <text x={62 + 510 * t} y="244" textAnchor="middle">{left + (right - left) * t}</text>
          </g>
        ))}
        <polygon points={points + ' 572,220 62,220'} fill="url(#density)" />
        <polyline points={points} fill="none" stroke="#007a70" strokeWidth="2.6" />
        <text x="317" y="272" textAnchor="middle">Position x</text>
      </svg>
    </figure>
  );
}

export default function App() {
  const [particles, setParticles] = useState('1');
  const [potential, setPotential] = useState('harmonic');
  const [result, setResult] = useState<SimulationResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  function clear() {
    setResult(null);
    setError('');
  }

  async function run(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    clear();
    setBusy(true);
    try {
      const response = await fetch('/simulate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ particles: Number(particles), potential }),
      });
      if (!response.ok) throw new Error(String(response.status));
      setResult(checkResult(await response.json()));
    } catch {
      setError('Could not calculate the ground state. Check the local API and try again.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <main>
      <header>
        <span className="eyebrow">Quantum Simulation Project</span>
        <h1>Ground state</h1>
        <p>Explore identical, noninteracting bosons in a one-dimensional trap. Each occupies the same orbital.</p>
      </header>
      <section className="workspace">
        <form onSubmit={run}>
          <fieldset disabled={busy}>
            <legend>System</legend>
            <label>Potential
              <select value={potential} onChange={e => { setPotential(e.target.value); clear(); }}>
                <option value="harmonic">Harmonic oscillator</option>
                <option value="square_well">Infinite square well</option>
              </select>
            </label>
            <label>Particles (1–100)
              <input type="number" required min="1" max="100" step="1" value={particles}
                onChange={e => { setParticles(e.target.value); clear(); }} />
            </label>
            <button>{busy ? 'Solving…' : 'Run simulation'}</button>
          </fieldset>
          <small>{potential === 'harmonic' ? 'V(x) = x² / 2 on [−8, 8]' : 'V(x) = 0 inside [0, 1]'}</small>
          <small>401 grid points · ψ = 0 at both walls</small>
        </form>
        <article aria-live="polite" aria-busy={busy}>
          {error && <p role="alert">{error}</p>}
          {result ? (
            <>
              <dl>
                <div><dt>Total energy</dt><dd>{result.energy.toFixed(6)}</dd></div>
                <div><dt>Energy per particle</dt><dd>{result.single_particle_energy.toFixed(6)}</dd></div>
              </dl>
              <DensityPlot {...result} />
            </>
          ) : !error && <p>{busy ? 'Solving the discretized Hamiltonian…' :
            'Run a simulation to see the ground-state energy and probability density.'}</p>}
        </article>
      </section>
      <footer>Dimensionless units · ℏ = m = 1 · Centered finite differences</footer>
    </main>
  );
}
