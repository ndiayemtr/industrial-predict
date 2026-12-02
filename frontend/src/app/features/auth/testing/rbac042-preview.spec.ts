import { TestBed } from '@angular/core/testing';
import { By } from '@angular/platform-browser';
import { ProfessionalAuthService } from '../professional-auth.service';
import { CompanyUserPermissionsEditorComponent } from '../components/company-user-permissions-editor/company-user-permissions-editor.component';
import { Rbac042PreviewComponent, previewPermissions } from './rbac042-preview';

describe('Recette RBAC042 sans transport', () => {
  afterEach(() => { vi.restoreAllMocks(); TestBed.resetTestingModule(); });
  async function setup() {
    vi.spyOn(HTMLElement.prototype, 'getClientRects').mockReturnValue({length: 1} as DOMRectList);
    await TestBed.configureTestingModule({imports: [Rbac042PreviewComponent]}).compileComponents();
    const fixture = TestBed.createComponent(Rbac042PreviewComponent);
    fixture.detectChanges(); await fixture.whenStable();
    const editor = fixture.debugElement.query(By.directive(CompanyUserPermissionsEditorComponent)).componentInstance as CompanyUserPermissionsEditorComponent;
    return {fixture, editor, root: fixture.componentInstance, element: fixture.nativeElement as HTMLElement};
  }
  it('utilise des contrats synthétiques valides et aucun client HTTP', async () => {
    const {element, editor, root} = await setup();
    expect(editor.auth).toBe(root.transport);
    expect(editor.auth instanceof ProfessionalAuthService).toBe(false);
    expect(element.textContent).toContain('Aucune session DEV');
    expect(previewPermissions().scope.siteIds).toBeNull();
    expect(previewPermissions(true).delegablePermissions).toContain('predictions:analyze');
  });
  it('affiche les cases attribuées et les droits verrouillés avec leur motif', async () => {
    const {fixture, editor, element} = await setup();
    editor.edit(); fixture.detectChanges();
    expect(element.querySelector<HTMLInputElement>('[data-permission="companies:read"]')?.checked).toBe(true);
    expect(element.querySelector<HTMLInputElement>('[data-permission="predictions:read"]')?.checked).toBe(false);
    expect(element.querySelectorAll('input:disabled').length).toBe(4);
    expect(element.textContent).toContain('Droit administratif protégé');
    expect(element.textContent).toContain('Incompatible avec le rôle');
  });
  it('permet la confirmation mais bloque toute écriture sans succès fictif', async () => {
    const network = vi.spyOn(XMLHttpRequest.prototype, 'open').mockImplementation(() => { throw new Error('Network forbidden'); });
    const fetch = vi.spyOn(globalThis, 'fetch').mockRejectedValue(new Error('Network forbidden'));
    const {fixture, editor, root, element} = await setup();
    const saved = vi.fn(); editor.saved.subscribe(saved);
    editor.edit(); editor.selected.update(old => new Set([...old, 'predictions:read']));
    editor.reason.set('Recette visuelle synthétique'); editor.review(); fixture.detectChanges();
    expect(element.textContent).toContain('Confirmer les changements');
    editor.submit(); fixture.detectChanges();
    expect(root.transport.blocked()).toBe(true);
    expect(element.textContent).toContain('Aucun PATCH envoyé');
    expect(saved).not.toHaveBeenCalled(); expect(network).not.toHaveBeenCalled(); expect(fetch).not.toHaveBeenCalled();
    expect(editor.requiresReload()).toBe(true);
  });
  it('réinitialise le delta et le motif au changement de fixture', async () => {
    const {fixture, editor, root} = await setup();
    editor.edit(); editor.reason.set('Recette synthétique'); root.select(true); fixture.detectChanges();
    expect(editor.stage()).toBe('view'); expect(editor.reason()).toBe('');
    expect(editor.data().role).toBe('company_admin');
  });
  it('ouvre le meme panneau depuis le collaborateur et le referme avec Echap', async () => {
    const {fixture, element} = await setup();
    const panel = element.querySelector<HTMLElement>('[role="dialog"]')!;
    expect(panel.getAttribute('aria-modal')).toBe('true');
    expect(panel.textContent).toContain('Détail des accès');
    panel.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true}));
    fixture.detectChanges();
    expect(element.querySelector('[role="dialog"]')).toBeNull();
    element.querySelector<HTMLButtonElement>('header button')!.click(); fixture.detectChanges();
    expect(element.querySelector('[data-edit]')).not.toBeNull();
  });
  it('presente le delta, exige un motif valide et conserve les verrous', async () => {
    const {fixture, editor, element} = await setup();
    element.querySelector<HTMLButtonElement>('[data-edit]')!.click(); fixture.detectChanges();
    expect(element.textContent).toContain('Aucune modification.');
    const change = (permission: string, checked: boolean) => {
      const box = element.querySelector<HTMLInputElement>(`[data-permission="${permission}"]`)!;
      box.checked = checked; box.dispatchEvent(new Event('change')); fixture.detectChanges();
    };
    change('companies:read', false); change('predictions:read', true);
    expect(element.querySelectorAll('.added')).toHaveLength(1);
    expect(element.querySelectorAll('.removed')).toHaveLength(1);
    change('permissions:manage', true);
    expect(editor.selected().has('permissions:manage')).toBe(false);
    editor.reason.set('court'); expect(editor.canReview()).toBe(false);
    editor.reason.set(' motif avec espaces '); expect(editor.canReview()).toBe(false);
    editor.reason.set('Acces requis pour intervention'); editor.review(); fixture.detectChanges();
    await fixture.whenStable();
    expect(element.querySelector('.delta-add')?.textContent).toContain('predictions:read');
    expect(element.querySelector('.delta-remove')?.textContent).toContain('companies:read');
    expect(document.activeElement).toBe(element.querySelector('[data-confirm]'));
    editor.back(); fixture.detectChanges(); await fixture.whenStable();
    expect(document.activeElement).toBe(element.querySelector('textarea'));
    editor.cancel(); fixture.detectChanges(); await fixture.whenStable();
    expect(document.activeElement).toBe(element.querySelector('[data-edit]'));
    expect(editor.hasChanges()).toBe(false);
  });
  it('permet de recharger le meme profil apres un echec sans succes fictif', async () => {
    const {fixture, editor, element} = await setup();
    editor.edit(); editor.selected.update(old => new Set([...old, 'predictions:read']));
    editor.reason.set('Recette sans transport'); editor.review(); editor.submit();
    fixture.detectChanges(); await fixture.whenStable();
    expect(document.activeElement).toBe(element.querySelector('.error[role="alert"]'));
    [...element.querySelectorAll<HTMLButtonElement>('button')].find(b => b.textContent?.includes('Recharger les permissions'))!.click();
    fixture.detectChanges(); await fixture.whenStable();
    const current = fixture.debugElement.query(By.directive(CompanyUserPermissionsEditorComponent)).componentInstance as CompanyUserPermissionsEditorComponent;
    expect(current.stage()).toBe('view'); expect(current.requiresReload()).toBe(false);
    expect(element.querySelector('.error')).toBeNull();
  });

});
