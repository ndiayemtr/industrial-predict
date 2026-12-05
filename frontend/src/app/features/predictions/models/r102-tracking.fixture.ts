// Isolated contract fixtures, never imported by the production application.
import { R102Tracking } from './r102-tracking.model';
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
