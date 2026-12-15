import { formatDuration } from './duration-display';

describe('Raw duration display, without backend rounding', () => {
  it.each([
    [null, '—'],
    [undefined, '—'],
    [NaN, '—'],
    [-1, '—'],
    [0, '0 s'],
    [1.25, '1,25 s'],
    [0.03 * 3600, 'environ 2 min'],
    [143.04 * 3600, 'environ 5 j 23 h'],
    [180 * 60, '3 h'],
    [3600, '1 h'],
    [59, '59 s'],
    [60, '1 min'],
    [86399, 'environ 1 j'],
    [0.001, '0,001 s'],
  ])('formats %s seconds as %s', (seconds, expected) =>
    expect(formatDuration(seconds)).toBe(expected),
  );
});
