import { InjectionToken } from '@angular/core';

/** Route-owned UI context only. Server authority and both session guards remain mandatory. */
export const WORKSPACE_SESSION_CONTEXT = new InjectionToken<'company' | 'platform'>(
  'Workspace session context',
  { providedIn: 'root', factory: () => 'company' },
);
