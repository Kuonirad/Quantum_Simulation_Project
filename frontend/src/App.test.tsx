import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, expect, test, vi } from 'vitest';
import App from './App';

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test('submits numerical inputs and clears stale output', async () => {
  const fetch = vi.fn().mockResolvedValue({
    ok: true,
    json: async () => ({ energy: 9.8696, single_particle_energy: 4.9348,
      x: [0, 0.5, 1], wavefunction: [0, Math.SQRT2, 0] }),
  });
  vi.stubGlobal('fetch', fetch);
  render(<App />);
  fireEvent.change(screen.getByRole('spinbutton'), { target: { value: '2' } });
  fireEvent.change(screen.getByRole('combobox'), { target: { value: 'square_well' } });
  fireEvent.click(screen.getByRole('button'));
  expect(await screen.findByText('9.869600')).toBeTruthy();
  expect(fetch).toHaveBeenCalledWith('/simulate', expect.objectContaining({
    method: 'POST', body: JSON.stringify({ particles: 2, potential: 'square_well' }),
  }));
  expect(screen.getByRole('img')).toBeTruthy();
  fireEvent.change(screen.getByRole('spinbutton'), { target: { value: '3' } });
  expect(screen.queryByRole('img')).toBeNull();
});

test.each([{ ok: false }, { ok: true, json: async () => ({ energy: 100 }) }])(
  'shows an error for failed or incomplete responses', async response => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(response));
    render(<App />);
    fireEvent.click(screen.getByRole('button'));
    expect(await screen.findByRole('alert')).toBeTruthy();
    expect(screen.queryByRole('img')).toBeNull();
  },
);
