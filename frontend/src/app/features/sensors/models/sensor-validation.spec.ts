import { sensorValidationMessage } from './sensor-validation';

describe('B-SEN-02 server validation messages', () => {
  it.each([['name', 150], ['code', 100], ['sensor_type', 100], ['unit', 30]] as const)('uses the actual Unicode limit for %s', (field, limit) => {
    expect(sensorValidationMessage(field, 'string_too_long')).toBe(`${limit} caractères Unicode maximum.`);
  });
  it.each(['missing', 'sensor_blank', 'string_too_short'])('explains required text for %s', type => {
    expect(sensorValidationMessage('name', type)).toContain('obligatoire');
  });
  it('explains null, text types, status and equipment without exposing server text', () => {
    expect(sensorValidationMessage('name', 'sensor_null_not_allowed')).toContain('ne peut pas être nul');
    expect(sensorValidationMessage('description', 'string_type')).toContain('textuelle non nulle');
    expect(sensorValidationMessage('status', 'enum')).toContain('Actif ou Inactif');
    expect(sensorValidationMessage('equipment_id', 'int_type')).toContain('équipement disponible');
    for (const type of [undefined, null, '<script>PRIVATE</script>', {}])
      expect(sensorValidationMessage('name', type)).toBe('Cette valeur n’est pas acceptée par le serveur.');
  });
});
