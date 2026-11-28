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
  readonly auth = inject(ProfessionalAuthService);
  readonly items = computed<readonly NavigationItem[]>(() => {
    if (!this.auth.localEnabled()) return NAVIGATION_ITEMS;
    const company = this.auth.activeCompany();
    return NAVIGATION_ITEMS.map(item => {
      if (item.status !== 'available') return item;
      if (item.id === 'dashboard' && company) return { ...item, path: `/entreprises/${company.companyId}/dashboard` as const };
      if (item.id === 'predictions' && this.auth.accessCompany()?.permissions.includes('predictions:read')) return item;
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
