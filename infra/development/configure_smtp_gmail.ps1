# Run manually in a local Windows PowerShell console. No network or application activation.
$ErrorActionPreference = 'Stop'
$smtpDirectory = 'D:\integration\industrial-predict\development\smtp-gmail'
$smtpFile = Join-Path $smtpDirectory 'smtp.json'
$smtpSid = [System.Security.Principal.WindowsIdentity]::GetCurrent().User
try {
    for ($smtpAncestor = [System.IO.DirectoryInfo]::new($smtpDirectory); $null -ne $smtpAncestor; $smtpAncestor = $smtpAncestor.Parent) {
        if ((Test-Path -LiteralPath $smtpAncestor.FullName) -and ((Get-Item -LiteralPath $smtpAncestor.FullName -Force).Attributes -band [System.IO.FileAttributes]::ReparsePoint)) { throw 'UNSAFE_PATH' }
    }
    if (Test-Path -LiteralPath $smtpFile) { throw 'EXISTING_CONFIGURATION' }
    if (-not (Test-Path -LiteralPath $smtpDirectory)) {
        $null = New-Item -ItemType Directory -Path $smtpDirectory
        $smtpAcl = [System.Security.AccessControl.DirectorySecurity]::new()
        $smtpAcl.SetOwner($smtpSid)
        $smtpAcl.SetAccessRuleProtection($true, $false)
        $smtpRule = [System.Security.AccessControl.FileSystemAccessRule]::new($smtpSid, 'FullControl', 'ContainerInherit,ObjectInherit', 'None', 'Allow')
        $smtpAcl.AddAccessRule($smtpRule)
        Set-Acl -LiteralPath $smtpDirectory -AclObject $smtpAcl
    }
    $smtpAcl = Get-Acl -LiteralPath $smtpDirectory
    if (-not $smtpAcl.AreAccessRulesProtected -or $smtpAcl.GetOwner([System.Security.Principal.SecurityIdentifier]).Value -ne $smtpSid.Value) { throw 'UNSAFE_ACL' }
    foreach ($smtpRule in $smtpAcl.GetAccessRules($true,$true,[System.Security.Principal.SecurityIdentifier])) {
        if ($smtpRule.IdentityReference.Value -ne $smtpSid.Value -or $smtpRule.AccessControlType -ne 'Allow') { throw 'UNSAFE_ACL' }
    }
    $smtpAddress = (Read-Host 'Adresse Gmail DEV').Trim().ToLowerInvariant()
    if ($smtpAddress -notmatch '^[a-z0-9._%+-]+@gmail\.com$') { throw 'INVALID_ADDRESS' }
    $smtpSecret = Read-Host "Mot de passe d'application Google (saisie masquee)" -AsSecureString
    if ($smtpSecret.Length -eq 0) { throw 'EMPTY_SECRET' }
    $smtpData = [ordered]@{host='smtp.gmail.com'; port=587; sender=$smtpAddress; username=$smtpAddress;
        password=(ConvertFrom-SecureString -SecureString $smtpSecret); application_origin='https://127.0.0.1:4443'}
    $smtpBytes = [System.Text.UTF8Encoding]::new($false).GetBytes(($smtpData | ConvertTo-Json))
    $smtpStream = [System.IO.File]::Open($smtpFile, [System.IO.FileMode]::CreateNew, [System.IO.FileAccess]::Write, [System.IO.FileShare]::None)
    try { $smtpStream.Write($smtpBytes, 0, $smtpBytes.Length) } finally { $smtpStream.Dispose() }
    $smtpFileAcl = [System.Security.AccessControl.FileSecurity]::new()
    $smtpFileAcl.SetOwner($smtpSid)
    $smtpFileAcl.SetAccessRuleProtection($true, $false)
    $smtpFileAcl.AddAccessRule([System.Security.AccessControl.FileSystemAccessRule]::new($smtpSid, 'FullControl', 'Allow'))
    Set-Acl -LiteralPath $smtpFile -AclObject $smtpFileAcl
    $smtpVerifiedAcl = Get-Acl -LiteralPath $smtpFile
    if (-not $smtpVerifiedAcl.AreAccessRulesProtected -or $smtpVerifiedAcl.GetOwner([System.Security.Principal.SecurityIdentifier]).Value -ne $smtpSid.Value) { throw 'UNSAFE_FILE_ACL' }
    foreach ($smtpRule in $smtpVerifiedAcl.GetAccessRules($true,$true,[System.Security.Principal.SecurityIdentifier])) {
        if ($smtpRule.IdentityReference.Value -ne $smtpSid.Value -or $smtpRule.AccessControlType -ne 'Allow') { throw 'UNSAFE_FILE_ACL' }
    }
    Write-Host 'Configuration privee creee, mot de passe protege par DPAPI. Transport non active.'
} catch {
    Write-Host 'Configuration refusee ou incomplete. Aucun envoi. Inspecter localement les chemins et ACL avant de recommencer.'
    exit 1
} finally {
    if ($null -ne $smtpSecret) { $smtpSecret.Dispose() }
    $smtpData = $null
    $smtpBytes = $null
}
