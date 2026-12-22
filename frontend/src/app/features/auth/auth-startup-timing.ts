import { defer, finalize, MonoTypeOperatorFunction } from 'rxjs';

/** Local performance entries only. No session, identity or URL is recorded. */
export function authStartupTiming<T>(phase: string): MonoTypeOperatorFunction<T> {
  return source => defer(() => {
    const name = `ip:auth:${phase}`;
    performance.mark?.(`${name}:start`);
    return source.pipe(finalize(() => performance.measure?.(name, `${name}:start`)));
  });
}
