import { WORKSPACE_SESSION_CONTEXT } from '../../features/auth/workspace-session-context';
import { PlatformAuthService } from '../../features/platform/platform-auth.service';
import { Component, computed, inject } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { IsActiveMatchOptions, NavigationEnd, PRIMARY_OUTLET, Router, RouterLink, RouterLinkActive } from '@angular/router';
import { filter, map, startWith } from 'rxjs';
import { ProfessionalAuthService } from '../../features/auth/professional-auth.service';
import { WORKSPACE_PERMISSIONS } from '../../features/auth/professional-workspace.guard';
import { NavigationItem } from '../navigation/navigation-item.model';
import { NAVIGATION_ITEMS } from '../navigation/navigation.config';
import { IconComponent } from '../../shared/ui/icon/icon.component';

@Component({
  selector: 'app-sidebar',
  standalone: true,
  imports: [RouterLink, RouterLinkActive, IconComponent],
  templateUrl: './sidebar.component.html',
  styleUrl: './sidebar.component.scss'
})
export class SidebarComponent {
  private readonly router = inject(Router);
  readonly isNotFound = toSignal(this.router.events.pipe(
    filter((event) => event instanceof NavigationEnd),
    startWith(null),
    map(() => {
      let route = this.router.routerState.snapshot.root;
      let child;
      while ((child = route.children.find((candidate) => candidate.outlet === PRIMARY_OUTLET))) route = child;
      return route.data['isNotFound'] === true;
    })
  ), { requireSync: true });
  readonly platform = inject(PlatformAuthService);
  readonly platformContext = inject(WORKSPACE_SESSION_CONTEXT) === 'platform';
  readonly auth = this.platformContext ? null : inject(ProfessionalAuthService);
  readonly items = computed<readonly NavigationItem[]>(() => {
    const auth = this.auth;
    if (!auth) return NAVIGATION_ITEMS.map(item => item.id === 'administration' && this.platform.authenticated()
      ? { id: item.id, label: item.label, status: 'available' as const, path: '/administration' as const, match: 'section' as const }
      : { id: item.id, label: item.label, status: 'coming-soon' as const });
    if (!auth.localEnabled()) return NAVIGATION_ITEMS;
    if (!auth.authenticated() || !auth.backendReady()) return [];
    const company = auth.contextCompany();
    if (!company) return [];
    const has = (permissions: readonly string[]) => permissions.every(p => company.permissions.some(value => value === p));
    return NAVIGATION_ITEMS.filter(item => {
      if (item.status !== 'available') return false;
      if (item.id === 'dashboard') return auth.activeCompany()?.companyId === company.companyId;
      if (item.id === 'data-acquisition') return has(['companies:read','assets:read','measurements:read']);
      if (item.id === 'analytics') return has(['companies:read','assets:read','measurements:read','predictions:read']);
      if (['equipment-monitoring','alerts','predictive-insights'].includes(item.id)) return has(['assets:read','measurements:read','predictions:read']);
      if (!auth.activeCompany() && !['predictions','data-acquisition'].includes(item.id)) return false;
      const permission = WORKSPACE_PERMISSIONS[item.id];
      return !!permission && has([permission]);
    }).map(item => item.id === 'dashboard'
      ? {...item, path: `/entreprises/${company.companyId}/dashboard` as const} : item);
  });
  readonly exactMatch: IsActiveMatchOptions = {
    paths: 'exact', queryParams: 'ignored', matrixParams: 'ignored', fragment: 'ignored'
  };
  readonly sectionMatch: IsActiveMatchOptions = { ...this.exactMatch, paths: 'subset' };
}
