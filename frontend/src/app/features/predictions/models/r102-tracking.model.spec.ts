import { parseTracking } from './r102-tracking.model';
import { pendingTracking, ownedTracking } from './r102-tracking.fixture';
describe('R102 tracking strict contract', () => {
  it('accepts logical pending and the complete immutable first event', () => {
    expect(parseTracking(pendingTracking, 2, 4, 1)).toEqual(pendingTracking);
    expect(parseTracking(ownedTracking, 2, 4, 1)).toEqual(ownedTracking);
  });
  it.each([
    { ...pendingTracking, company_id: 3 },
    { ...pendingTracking, equipment_id: 5 },
    { ...pendingTracking, recommendation_id: 2 },
    { ...pendingTracking, status: 'REJECTED' },
    { ...pendingTracking, version: 1 },
    { ...pendingTracking, owner_user_id: 17 },
    { ...ownedTracking, events: [] },
    { ...ownedTracking, owner_user_id: 23 },
    { ...ownedTracking, taken_at: null },
    { ...ownedTracking, events: [...ownedTracking.events, ...ownedTracking.events] },
    { ...pendingTracking, extra: true },
    { ...ownedTracking, taken_at: '2026-12-05T14:00:00' },
    { ...ownedTracking, version: true },
    { ...ownedTracking, events: [{ ...ownedTracking.events[0], action: 'ACTION_REQUIRED' }] },
  ])('rejects foreign scope or misleading state %#', (value) => {
    expect(() => parseTracking(value, 2, 4, 1)).toThrow();
  });
});
