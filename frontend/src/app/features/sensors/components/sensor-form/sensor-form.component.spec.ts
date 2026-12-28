import { ComponentFixture, TestBed } from '@angular/core/testing';
import { SensorFormComponent } from './sensor-form.component';

describe('Typed Sensor creation form', () => {
  let fixture: ComponentFixture<SensorFormComponent>, component: SensorFormComponent;
  beforeEach(async () => {
    await TestBed.configureTestingModule({ imports: [SensorFormComponent] }).compileComponents();
    fixture = TestBed.createComponent(SensorFormComponent); component = fixture.componentInstance;
    fixture.componentRef.setInput('initialParents', { company_id: 7, site_id: 9, equipment_id: 12 });
    fixture.componentRef.setInput('verifiedCompanyId', 7); fixture.componentRef.setInput('verifiedSiteId', 9); fixture.componentRef.setInput('verifiedEquipmentId', 12);
    fixture.detectChanges(); TestBed.tick(); fixture.detectChanges();
  });
  afterEach(() => TestBed.resetTestingModule());
  function fill() { component.form.patchValue({ name: ' Nom 日本 ', code: ' Code ', sensor_type: ' Type ', unit: ' mm/s ' }); }
  it.each([false, true])('preserves headings, field order and readonly values in edit mode %s', editMode => {
    if (editMode) fixture.componentRef.setInput('initialSensor', {
      id: 17, equipment_id: 12, name: 'Capteur', code: 'SEN', sensor_type: 'temperature', unit: '°C',
      status: 'active', description: null, created_at: '', updated_at: ''
    });
    fixture.componentRef.setInput('editMode', editMode); fixture.detectChanges(); TestBed.tick(); fixture.detectChanges();
    const root: HTMLElement = fixture.nativeElement;
    expect([...root.querySelectorAll('fieldset > legend > h2')].map(title => title.textContent))
      .toEqual(['Rattachement industriel', 'Informations du capteur']);
    expect([...root.querySelectorAll('.fields-grid input, .fields-grid select, .fields-grid textarea')].map(control => control.id))
      .toEqual(editMode ? ['sensor-name', 'sensor-code', 'sensor-status', 'sensor-description']
        : ['sensor-name', 'sensor-code', 'sensor-sensor_type', 'sensor-unit', 'sensor-status', 'sensor-description']);
    expect(root.querySelector('.description-field textarea')?.id).toBe('sensor-description');
    if (editMode) {
      expect([...root.querySelectorAll('.fields-grid .readonly-values dd')].map(value => value.textContent)).toEqual(['temperature', '°C']);
      expect(component.form.controls.sensor_type.disabled).toBe(true); expect(component.form.controls.unit.disabled).toBe(true);
    }
    const actions = [...root.querySelectorAll<HTMLButtonElement>('.actions button')];
    expect(actions.map(action => action.textContent?.trim())).toEqual(['Annuler', 'Enregistrer']);
    expect(actions.map(action => action.type)).toEqual(['button', 'submit']);
    const cancel = vi.fn(), submit = vi.fn(), update = vi.fn();
    component.cancelled.subscribe(cancel); component.submitted.subscribe(submit); component.updated.subscribe(update);
    actions[0].click(); expect(cancel).toHaveBeenCalledOnce(); expect(submit).not.toHaveBeenCalled(); expect(update).not.toHaveBeenCalled();
    fixture.componentRef.setInput('saving', true); fixture.detectChanges();
    expect(actions.every(action => action.disabled)).toBe(true);
    expect(actions[1].textContent).toBe('Enregistrement en cours…');
    expect(actions[1].getAttribute('aria-busy')).toBe('true');
    actions[0].click(); expect(cancel).toHaveBeenCalledOnce();
  });
  it('starts active with no description and a clean verified baseline', () => {
    expect(component.form.controls.status.value).toBe('active'); expect(component.form.controls.description.value).toBeNull(); expect(component.hasChanges()).toBe(false);
    expect(fixture.nativeElement.querySelectorAll('label[for]')).toHaveLength(9);
  });
  it.each([false, true])('keeps the primary button functional and scoped to preview mode %s', previewMode => {
    fixture.componentRef.setInput('previewMode', previewMode); fixture.detectChanges();
    const root: HTMLElement = fixture.nativeElement, button = root.querySelector<HTMLButtonElement>('button[type=submit]')!;
    const sent = vi.fn(), updated = vi.fn(); component.submitted.subscribe(sent); component.updated.subscribe(updated);
    expect(button.textContent).toBe(previewMode ? 'Valider la saisie' : 'Enregistrer');
    expect(getComputedStyle(button).minHeight).toBe('2.75rem');
    expect(getComputedStyle(button).display).toBe('inline-flex');
    button.focus(); expect(document.activeElement).toBe(button);
    button.click(); fixture.detectChanges(); expect(sent).not.toHaveBeenCalled();
    expect(root.querySelector('#sensor-name-error')?.textContent).toContain('obligatoire');
    expect(root.querySelector('.preview-result')).toBeNull();
    fill(); button.click(); fixture.detectChanges();
    if (previewMode) {
      expect(root.querySelector('.preview-result')?.textContent).toContain('Aucun enregistrement ni envoi');
      expect(sent).not.toHaveBeenCalled();
    } else {
      expect(sent).toHaveBeenCalledOnce(); expect(root.querySelector('.preview-result')).toBeNull();
    }
    expect(updated).not.toHaveBeenCalled();
    fixture.componentRef.setInput('blocked', true); fixture.detectChanges();
    const count = sent.mock.calls.length; button.click(); expect(sent).toHaveBeenCalledTimes(count);
    expect(button.disabled).toBe(true);
  });
  it('keeps pending verification neutral and blocks submit without marking new fields touched', () => {
    fill(); component.form.controls.company_id.markAsTouched();
    const sent = vi.fn(), updated = vi.fn(); component.submitted.subscribe(sent); component.updated.subscribe(updated);
    fixture.componentRef.setInput('verifiedCompanyId', null);
    fixture.componentRef.setInput('fieldErrors', { name: 'Refus déjà reçu' });
    fixture.componentRef.setInput('checkingReferences', true); fixture.detectChanges(); TestBed.tick(); fixture.detectChanges();
    const root: HTMLElement = fixture.nativeElement;
    expect(root.querySelector('form')?.getAttribute('aria-busy')).toBe('true');
    expect(root.querySelectorAll('[aria-invalid="true"]')).toHaveLength(0);
    expect([...root.querySelectorAll('.field-error')].every(error => !error.textContent?.trim())).toBe(true);
    expect(root.querySelector<HTMLButtonElement>('button[type=submit]')?.disabled).toBe(true);
    component.submit(); expect(sent).not.toHaveBeenCalled(); expect(updated).not.toHaveBeenCalled();
    expect(component.form.controls.name.touched).toBe(false);
    fixture.componentRef.setInput('checkingReferences', false); fixture.detectChanges();
    expect(component.error('company_id')).toContain('référence disponible');
    expect(component.error('name')).toBe('Refus déjà reçu');
    fixture.componentRef.setInput('verifiedCompanyId', 7); fixture.componentRef.setInput('fieldErrors', {});
    fixture.detectChanges(); TestBed.tick(); fixture.detectChanges();
    expect(root.querySelectorAll('[aria-invalid="true"]')).toHaveLength(0);
    component.submit(); expect(sent).toHaveBeenCalledOnce();
  });
  it.each([false, true])('uses Nebular danger styling only on displayed errors in edit mode %s', editMode => {
    if (editMode) {
      fixture.componentRef.setInput('initialSensor', { id: 17, equipment_id: 12, name: 'Capteur', code: 'SEN',
        sensor_type: 'temperature', unit: '°C', status: 'active', description: null, created_at: '', updated_at: '' });
      fixture.componentRef.setInput('editMode', true); fixture.detectChanges(); TestBed.tick(); fixture.detectChanges();
    }
    const root: HTMLElement = fixture.nativeElement, name = root.querySelector<HTMLInputElement>('#sensor-name')!;
    const normalBorder = getComputedStyle(name).borderTopColor;
    component.form.controls.name.setValue(''); component.form.controls.name.markAsTouched(); fixture.detectChanges();
    expect(name.getAttribute('aria-invalid')).toBe('true');
    expect(getComputedStyle(name).borderTopColor).toBe('rgb(219, 44, 102)');
    expect(root.querySelector('#sensor-name-error')?.textContent).toContain('obligatoire');
    expect(getComputedStyle(root.querySelector('#sensor-name-error')!).color).toBe('rgb(148, 18, 78)');
    component.form.controls.name.setValue('Corrigé'); fixture.detectChanges();
    expect(name.hasAttribute('aria-invalid')).toBe(false); expect(getComputedStyle(name).borderTopColor).toBe(normalBorder);
    expect(root.querySelector('#sensor-name-error')?.textContent).toBe('');
    component.form.controls.status.setValue('INVALID' as never); component.form.controls.status.markAsTouched(); fixture.detectChanges();
    expect(getComputedStyle(root.querySelector('#sensor-status')!).borderTopColor).toBe('rgb(219, 44, 102)');
    fixture.componentRef.setInput('fieldErrors', { description: 'Cette valeur n’est pas acceptée par le serveur.' }); fixture.detectChanges();
    expect(getComputedStyle(root.querySelector('#sensor-description')!).borderTopColor).toBe('rgb(219, 44, 102)');
    expect(getComputedStyle(root.querySelector('#sensor-description-error')!).color).toBe('rgb(148, 18, 78)');
  });
  it.each([['name',150],['code',100],['sensor_type',100],['unit',30]] as const)('validates required Unicode code points for %s with limit %s', (field,limit) => {
    const control = component.form.controls[field];
    for (const value of ['', '   ', '\n\t', '\u00a0\ufeff\u3000']) { control.setValue(value); expect(control.hasError('required')).toBe(true); }
    control.setValue('😀'.repeat(limit)); expect(control.valid).toBe(true);
    control.setValue('😀'.repeat(limit+1)); expect(control.hasError('maxlength')).toBe(true);
    control.markAsTouched(); expect(component.error(field)).toBe(`${limit} caractères Unicode maximum.`);
  });
  it('emits a strict payload with trimmed required text and preserves untouched description omission', () => {
    const sent = vi.fn(); component.submitted.subscribe(sent); fill(); component.submit();
    expect(sent).toHaveBeenCalledWith({ equipment_id: 12, name: 'Nom 日本', code: 'Code', sensor_type: 'Type', unit: 'mm/s', status: 'active' });
  });
  it.each(componentFields())('trims creation text before applying the %s limit and sending', (field, limit) => {
    const sent = vi.fn(); component.submitted.subscribe(sent); fill();
    component.form.controls[field].setValue(' ' + '😀'.repeat(limit) + ' '); component.submit();
    expect(sent).toHaveBeenCalledOnce(); expect(sent.mock.calls[0][0][field]).toBe('😀'.repeat(limit));
  });
  it.each(['', null, ' Ligne 1\n日本 '])('preserves explicit description %s', description => {
    const sent = vi.fn(); component.submitted.subscribe(sent); fill(); component.form.controls.description.setValue(description); component.form.controls.description.markAsDirty(); component.submit();
    expect(sent.mock.calls[0][0].description).toBe(description); expect(Object.hasOwn(sent.mock.calls[0][0], 'description')).toBe(true);
  });
  it('maps explicit removal to null and focuses the description', () => {
    fill(); component.form.controls.description.setValue('Texte'); component.removeDescription();
    expect(component.form.controls.description.value).toBeNull(); expect(component.form.controls.description.dirty).toBe(true); expect(document.activeElement?.id).toBe('sensor-description');
  });
  it('rejects unsupported status and focuses the first invalid field', () => {
    const sent = vi.fn(); component.submitted.subscribe(sent); component.submit(); expect(sent).not.toHaveBeenCalled(); expect(document.activeElement?.id).toBe('sensor-name');
    fill(); component.form.controls.status.setValue('ACTIVE' as never); component.submit(); expect(sent).not.toHaveBeenCalled(); expect(document.activeElement?.id).toBe('sensor-status');
  });
  it('clears descendants when company/site changes and never submits unverified references', () => {
    const sent = vi.fn(), company = vi.fn(), site = vi.fn(); component.submitted.subscribe(sent); component.companyChanged.subscribe(company); component.siteChanged.subscribe(site);
    fill(); component.form.controls.company_id.setValue(8); expect(company).toHaveBeenCalledWith(8);
    expect(component.form.getRawValue()).toMatchObject({ site_id: null, equipment_id: null }); component.submit(); expect(sent).not.toHaveBeenCalled();
    component.form.controls.site_id.setValue(10); expect(site).toHaveBeenCalledWith(10); expect(component.form.controls.equipment_id.value).toBeNull();
  });
  it.each(['saving','blocked'])('prevents submit while %s', state => {
    const sent = vi.fn(); component.submitted.subscribe(sent); fill(); fixture.componentRef.setInput(state, true); fixture.detectChanges(); component.submit();
    expect(sent).not.toHaveBeenCalled(); expect(fixture.nativeElement.querySelector('button[type=submit]').disabled).toBe(true);
  });
});

function componentFields() {
  return [['name', 150], ['code', 100], ['sensor_type', 100], ['unit', 30]] as const;
}
