"""SEN-WRITE-01 strict command contracts; no database or runtime activation."""
import pytest
from pydantic import ValidationError
from app.api.routes.sensor_write import ProfessionalSensorCreate, ProfessionalSensorPatch, write_path

BASE = dict(name='Test',code='DEV-SEN-01',sensor_type='temperature',unit='°C',equipment_id=1)


@pytest.mark.parametrize('field', ['name','code','status'])
@pytest.mark.parametrize('value', [None, '', '   '])
def test_patch_reuses_nonblank_and_nonnull_contract(field, value):
    with pytest.raises(ValidationError):
        ProfessionalSensorPatch(**{field:value})


@pytest.mark.parametrize('field', ['equipment_id','sensor_type','unit','id','company_id','write_version'])
def test_patch_rejects_immutable_or_untrusted_fields(field):
    with pytest.raises(ValidationError):
        ProfessionalSensorPatch(**{field:1})


def test_patch_omission_and_nullable_description():
    assert ProfessionalSensorPatch().model_dump(exclude_unset=True) == {}
    assert ProfessionalSensorPatch(description=None).model_dump(exclude_unset=True) == {'description':None}
    assert ProfessionalSensorPatch(name=' Valid ').name == ' Valid '


def test_create_reuses_contract_and_refuses_scope_in_body():
    assert ProfessionalSensorCreate(**BASE).code == BASE['code']
    with pytest.raises(ValidationError):
        ProfessionalSensorCreate(**BASE, company_id=1)


@pytest.mark.parametrize('method,path,expected', [
    ('POST','/api/v1/sensors',True),('PATCH','/api/v1/sensors/1',True),
    ('DELETE','/api/v1/sensors/1',False),('PUT','/api/v1/sensors/1',False),
    ('POST','/api/v1/measurements',False),('PATCH','/api/v1/sensors/0',False),
])
def test_surface_is_exact(method,path,expected):
    assert write_path(method,path) is expected
