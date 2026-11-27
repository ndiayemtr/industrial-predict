"""Windows-user-bound DPAPI configuration. No implicit loading or network I/O."""
import base64
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import subprocess

from app.invitation_smtp import SmtpInvitationConfig, SmtpInvitationDelivery, InvitationMailUnavailable

PRIVATE_PATH = Path(r'D:\integration\industrial-predict\development\smtp-gmail\smtp.json')


def _check_private_file(path):
    if os.name != 'nt' or path != PRIVATE_PATH or not path.is_absolute():
        raise ValueError()
    # Reject all reparse ancestors, including junctions (not just symlinks).
    for part in (path, *path.parents):
        if part.lstat().st_file_attributes & 0x400:
            raise ValueError()
    if not path.is_file() or not 0 < path.stat().st_size <= 65536:
        raise ValueError()
    script = r'''
$ErrorActionPreference = 'Stop'
try {
 $sid = [System.Security.Principal.WindowsIdentity]::GetCurrent().User
 $p = $env:IP_SMTP_ACL_PATH
 foreach ($item in @($p, [System.IO.Path]::GetDirectoryName($p))) {
  $acl = Get-Acl -LiteralPath $item
  if ($acl.GetOwner([System.Security.Principal.SecurityIdentifier]).Value -ne $sid.Value -or -not $acl.AreAccessRulesProtected) { throw 'DENIED' }
  $rules = @($acl.GetAccessRules($true,$true,[System.Security.Principal.SecurityIdentifier]))
  if ($rules.Count -eq 0) { throw 'DENIED' }
  foreach ($rule in $rules) {
   if ($rule.IdentityReference.Value -ne $sid.Value -or $rule.AccessControlType -ne 'Allow') { throw 'DENIED' }
  }
 }
 [Console]::Write('OK')
} catch { exit 1 }
'''
    executable = Path(os.environ.get('SystemRoot', r'C:\Windows')) / 'System32/WindowsPowerShell/v1.0/powershell.exe'
    result = subprocess.run([str(executable), '-NoProfile', '-NonInteractive', '-EncodedCommand',
        base64.b64encode(script.encode('utf-16-le')).decode('ascii')],
        env={**{k: v for k, v in os.environ.items() if k.lower() != 'psmodulepath'},
             'IP_SMTP_ACL_PATH': str(path)}, capture_output=True, timeout=15, check=False)
    if result.returncode != 0 or result.stdout != b'OK':
        raise ValueError()


def _decrypt_password(value):
    """ConvertFrom-SecureString's default Windows DPAPI hex, current user only."""
    if os.name != 'nt' or type(value) is not str or not 32 <= len(value) <= 32768:
        raise ValueError()
    encrypted = bytes.fromhex(value)

    class Blob(ctypes.Structure):
        _fields_ = [('size', wintypes.DWORD), ('data', ctypes.POINTER(ctypes.c_ubyte))]

    source = (ctypes.c_ubyte * len(encrypted)).from_buffer_copy(encrypted)
    incoming, outgoing = Blob(len(encrypted), source), Blob()
    crypt = ctypes.WinDLL('crypt32', use_last_error=True)
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    crypt.CryptUnprotectData.argtypes = [ctypes.POINTER(Blob), ctypes.c_void_p, ctypes.c_void_p,
        ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(Blob)]
    crypt.CryptUnprotectData.restype = wintypes.BOOL
    kernel.LocalFree.argtypes = [ctypes.c_void_p]
    kernel.LocalFree.restype = ctypes.c_void_p
    if not crypt.CryptUnprotectData(ctypes.byref(incoming), None, None, None, None, 1, ctypes.byref(outgoing)):
        raise ValueError()
    try:
        if not 0 < outgoing.size <= 8192:
            raise ValueError()
        return ctypes.string_at(outgoing.data, outgoing.size).decode('utf-16-le')
    finally:
        ctypes.memset(outgoing.data, 0, outgoing.size)
        kernel.LocalFree(outgoing.data)


def load_smtp_config():
    """Explicit fixed-path load; refuses missing/extra fields, unsafe ACL or DPAPI."""
    try:
        _check_private_file(PRIVATE_PATH)

        def unique(pairs):
            result = {}
            for key, value in pairs:
                if key in result:
                    raise ValueError()
                result[key] = value
            return result

        values = json.loads(PRIVATE_PATH.read_text(encoding='utf-8'), object_pairs_hook=unique)
        if type(values) is not dict or set(values) != {'host', 'port', 'sender', 'username', 'password', 'application_origin'}:
            raise ValueError()
        values['password'] = _decrypt_password(values['password'])
        config = SmtpInvitationConfig(**values)
        SmtpInvitationDelivery(config).validate_config()
        return config
    except Exception:
        pass
    raise InvitationMailUnavailable() from None
