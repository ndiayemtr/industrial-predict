// Isolated contract fixtures, never imported by the production application.
import { R102Tracking, DecisionAction, trackingTarget } from './r102-tracking.model';
export const pendingTracking: R102Tracking = {
  recommendation_id: 1,
  company_id: 2,
  equipment_id: 4,
  status: 'PENDING',
  version: 0,
  owner_user_id: null,
  taken_at: null,
  events: [],
};
export const ownedTracking: R102Tracking = {
  ...pendingTracking,
  status: 'UNDER_REVIEW',
  version: 1,
  owner_user_id: 17,
  taken_at: '2026-12-05T14:00:00Z',
  events: [
    {
      id: 1,
      recommendation_id: 1,
      action: 'TAKE_OWNERSHIP',
      from_status: 'PENDING',
      to_status: 'UNDER_REVIEW',
      version: 1,
      actor_user_id: 17,
      occurred_at: '2026-12-05T14:00:00Z',
    },
  ],
};

export function decidedTracking(
  action: DecisionAction,
  underReview = true,
  actor = 17,
  comment: string | null = 'Motif de recette',
): R102Tracking {
  const source = underReview ? ownedTracking : pendingTracking;
  const occurred_at = '2026-12-07T12:00:00Z';
  return {
    ...source,
    status: trackingTarget(action),
    version: underReview ? 2 : 1,
    owner_user_id: underReview ? ownedTracking.owner_user_id : actor,
    taken_at: underReview ? ownedTracking.taken_at : occurred_at,
    events: [
      ...source.events,
      {
        id: underReview ? 2 : 1,
        recommendation_id: 1,
        action,
        from_status: underReview ? 'UNDER_REVIEW' : 'PENDING',
        to_status: trackingTarget(action),
        version: underReview ? 2 : 1,
        actor_user_id: actor,
        occurred_at,
        ...(comment === null ? {} : { comment }),
      },
    ],
  };
}
