import { parseTracking, trackingCommand, normalizeTrackingComment } from './r102-tracking.model';
import { decidedTracking } from './r102-tracking.fixture';
import { pendingTracking, ownedTracking } from './r102-tracking.fixture';
describe('R102 tracking strict contract', () => {
  it.each(['CONFIRM_ACTION', 'REJECT'] as const)(
    'accepts %s from both states while preserving the initial owner',
    (action) => {
      for (const underReview of [false, true]) {
        const value = decidedTracking(action, underReview, 23);
        expect(parseTracking(value, 2, 4, 1)).toEqual(value);
        expect(value.owner_user_id).toBe(underReview ? 17 : 23);
      }
    },
  );
  it('normalizes requests, preserves Unicode limits and refuses blank rejection', () => {
    expect(
      trackingCommand({
        kind: 'decide',
        action: 'CONFIRM_ACTION',
        expectedVersion: 0,
        comment: ' \u00a0 ',
      }),
    ).toEqual({ action: 'CONFIRM_ACTION', expected_version: 0 });
    expect(
      trackingCommand({
        kind: 'decide',
        action: 'REJECT',
        expectedVersion: 1,
        comment: ' \ufeffMotif\r\nsuite\u00a0 ',
      }),
    ).toEqual({ action: 'REJECT', expected_version: 1, comment: 'Motif\nsuite' });
    for (const comment of ['', '   ', '\u00a0\u2003'])
      expect(() =>
        trackingCommand({ kind: 'decide', action: 'REJECT', expectedVersion: 0, comment }),
      ).toThrow();
    expect(normalizeTrackingComment('🔧'.repeat(500))).toHaveLength(1000);
    expect(() => normalizeTrackingComment('🔧'.repeat(501))).toThrow();
  });
  it('rejects malformed final histories and incomplete justifications', () => {
    const v = decidedTracking('REJECT');
    for (const events of [
      [...v.events, { ...v.events[1], id: 3, version: 3 }],
      [v.events[0], { ...v.events[1], comment: ' ' }],
      [v.events[0], { ...v.events[1], from_status: 'PENDING' }],
      [v.events[0], { ...v.events[1], actor_user_id: 0 }],
      [v.events[1], v.events[0]],
    ]) {
      expect(() => parseTracking({ ...v, events }, 2, 4, 1)).toThrow();
    }
  });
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

describe('Current scoped display identities', () => {
  it('accepts current name or email labels and preserves the legacy contract', () => {
    const value = {...decidedTracking('CONFIRM_ACTION', true, 23), identities: [
      {user_id: 17, label: 'Ada Lovelace'}, {user_id: 23, label: 'actor@example.test'},
    ]};
    expect(parseTracking(value,2,4,1)).toEqual(value);
    expect(parseTracking(ownedTracking,2,4,1)).toEqual(ownedTracking);
  });
  it.each([
    null, {}, [{user_id: 99,label:'foreign@example.test'}],
    [{user_id:17,label:' '}], [{user_id:17,label:' padded '}],
    [{user_id:17,label:'x'.repeat(255)}], [{user_id:17,label:'a\nb'}],
    [{user_id:17,label:'name',email:'extra@example.test'}],
    [{user_id:17,label:'name'},{user_id:17,label:'duplicate'}],
  ])('refuses invalid, unrelated or excessive identity metadata %#', identities => {
    expect(()=>parseTracking({...ownedTracking,identities},2,4,1)).toThrow();
  });
  it('does not accept an identity on an unassigned pending recommendation', () => {
    expect(()=>parseTracking({...pendingTracking,identities:[{user_id:17,label:'name'}]},2,4,1)).toThrow();
  });
});
