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
    const company = auth.activeCompany();
    return NAVIGATION_ITEMS.map(item => {
      if (item.id === 'administration' && this.platform.authenticated()) {
        return { id: 'administration', label: 'Administration', status: 'available' as const, path: '/administration' as const, match: 'section' as const };
      }
      if (item.status !== 'available') return item;
      if(item.id==='data-acquisition')return (['companies:read','assets:read','measurements:read'] as const).every(p=>auth.accessCompany()?.permissions.includes(p))?item:{id:item.id,label:item.label,status:'coming-soon' as const};
      if (item.id === 'analytics' && !(['companies:read','assets:read','measurements:read','predictions:read'] as const).every(p=>company?.permissions.includes(p))) return {id:item.id,label:item.label,status:'coming-soon' as const};
      if (['equipment-monitoring', 'alerts', 'predictive-insights'].includes(item.id) && !(['assets:read', 'measurements:read', 'predictions:read'] as const)
        .every(p => company?.permissions.includes(p))) return { id: item.id, label: item.label, status: 'coming-soon' as const };
      if (item.id === 'dashboard' && company) return { ...item, path: `/entreprises/${company.companyId}/dashboard` as const };
      if (item.id === 'predictions' && auth.accessCompany()?.permissions.includes('predictions:read')) return item;
      const permission = WORKSPACE_PERMISSIONS[item.id];
      if (company && permission && company.permissions.some(p => p === permission)) return item;
      return { id: item.id, label: item.label, status: 'coming-soon' as const };
    });
  });
  readonly exactMatch: IsActiveMatchOptions = {
    paths: 'exact', queryParams: 'ignored', matrixParams: 'ignored', fragment: 'ignored'
  };
  readonly sectionMatch: IsActiveMatchOptions = { ...this.exactMatch, paths: 'subset' };
}
