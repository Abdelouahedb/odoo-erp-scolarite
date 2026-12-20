$ErrorActionPreference='Stop'
$svc=Get-Service -Name 'odoo-server-19.0'
if ($svc.Status -ne 'Running') { throw 'Demarrez le service Odoo 19 avant le correctif.' }
$reg=Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Services\odoo-server-19.0\Parameters'
$python=$reg.Application.Trim('"')
if ($reg.AppParameters -notmatch '^\s*"([^"]+\\odoo-bin)"\s+(?:-c|--config)\s+"([^"]+)"\s*$') { throw 'Configuration du service non standard. Aucune modification.' }
$server=Split-Path -Parent $Matches[1]
$conf=$Matches[2]
if (!(Test-Path -LiteralPath $conf -PathType Leaf) -or !(Test-Path -LiteralPath $python -PathType Leaf)) {throw 'Odoo ou odoo.conf introuvable.'}
Write-Host "Odoo 19 - Configuration detectee : $conf"
& $python -I -B -c "import importlib.util as u,sys;sys.exit(int(u.find_spec('pdfminer') is None))"
if ($LASTEXITCODE -ne 0) {
 & $python -I -m pip install --disable-pip-version-check --only-binary=:all: pdfminer.six
 if ($LASTEXITCODE -ne 0) {throw 'Installation pdfminer.six impossible.'}
}
& $python -I -B -c "import PyPDF2"
if ($LASTEXITCODE -ne 0) {
 & $python -I -m pip install --disable-pip-version-check --only-binary=:all: PyPDF2==2.12.1
 if ($LASTEXITCODE -ne 0) {throw 'Installation PyPDF2 impossible.'}
}
& $python -I -B (Join-Path $env:FIXROOT 'install.py') --install $server $conf
if ($LASTEXITCODE -ne 0) {throw 'Installation interrompue. Voir le message ci-dessus.'}
