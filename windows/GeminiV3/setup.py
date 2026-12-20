import os
import re
import sys
import winreg
from pathlib import Path

import pywintypes
import win32crypt
import win32file as wf
import win32security as sec


def destination(conf, server):
    sys.path.insert(0, str(server))
    import odoo.cli
    import odoo.modules.module as module
    import odoo.tools

    odoo.tools.config.parse_config(
        ["-c", str(conf), "--no-http", "--max-cron-threads=0", "--logfile="]
    )
    module.initialize_sys_path()
    folder = module.get_module_path("scolarite_ai_summary")
    if not folder:
        raise ValueError("Module scolarite_ai_summary introuvable.")
    code = Path(folder) / "gemini.py"
    if not code.is_file() or "parents[2]" not in code.read_text(encoding="utf-8-sig"):
        raise ValueError("Version du module inattendue.")
    print("Module Odoo actif :", folder)
    return code.resolve().parents[2] / "private" / "gemini.dpapi"


def save(p, account, key):
    if p.exists():
        raise ValueError("Une configuration existe deja. Aucun remplacement.")
    sid = {
        "localsystem": "S-1-5-18",
        "nt authority\\networkservice": "S-1-5-20",
        "nt authority\\localservice": "S-1-5-19",
    }.get(account.lower())
    if not sid:
        sid = sec.ConvertSidToStringSid(sec.LookupAccountName(None, account)[0])
    attr = pywintypes.SECURITY_ATTRIBUTES()
    attr.SECURITY_DESCRIPTOR = sec.ConvertStringSecurityDescriptorToSecurityDescriptor(
        "D:P(A;;FA;;;SY)(A;;FA;;;BA)(A;;FR;;;" + sid + ")", 1
    )
    blob = win32crypt.CryptProtectData(key, "ENSIASD", None, None, None, 5)
    if win32crypt.CryptUnprotectData(blob, None, None, None, 1)[1] != key:
        raise ValueError("Echec du chiffrement.")
    p.parent.mkdir(exist_ok=True)
    if p.parent.resolve() != p.parent:
        raise ValueError("Dossier prive redirige.")
    handle = wf.CreateFile(str(p), 0x40000000, 0, attr, 1, 128, None)
    try:
        if wf.WriteFile(handle, blob)[1] != len(blob):
            raise OSError("Ecriture incomplete.")
    finally:
        handle.Close()


def detect():
    with winreg.OpenKey(
        winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Services\odoo-server-19.0"
    ) as k:
        account = winreg.QueryValueEx(k, "ObjectName")[0]
        with winreg.OpenKey(k, "Parameters") as sub:
            args = winreg.QueryValueEx(sub, "AppParameters")[0]
    match = re.fullmatch(r'\s*"[^"]+\\odoo-bin"\s+(?:-c|--config)\s+"([^"]+)"\s*', args)
    if not match:
        raise ValueError("Configuration Odoo non standard.")
    server = Path(args.strip().split('"')[1]).parent
    os.chdir(server)
    return destination(Path(match[1]), server), account


DIALOG = r"""
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Windows.Forms
function CheckInput([string]$v){
 if (!$v.Length){return 'Champ vide. Copiez la cle sur ce PC puis utilisez Ctrl+V.'}
 if ($v -match '[^!-~]'){return 'Espace ou caractere non valide. Recopiez uniquement la cle.'}
 if ($v.Length -lt 20){return 'Saisie trop courte. Copiez la cle complete.'}
 return 'Vous pouvez enregistrer. Testez ensuite la cle dans Odoo.'
}
[Windows.Forms.Application]::EnableVisualStyles()
$f=New-Object Windows.Forms.Form
$f.Text='Gemini V3 - Odoo 19'
$f.StartPosition='CenterScreen'
$f.ClientSize=New-Object Drawing.Size(520,190)
$f.TopMost=$true
$l=New-Object Windows.Forms.Label
$l.SetBounds(20,16,480,24)
$l.Text='Collez votre cle personnelle Gemini dans le champ masque (Ctrl+V).'
$t=New-Object Windows.Forms.TextBox
$t.SetBounds(20,44,480,26)
$t.UseSystemPasswordChar=$true
$m=New-Object Windows.Forms.Label
$m.SetBounds(20,84,480,46)
$b=New-Object Windows.Forms.Button
$b.SetBounds(370,138,130,32)
$b.Text='Enregistrer'
$b.DialogResult='OK'
$f.Controls.AddRange(@($l,$t,$m,$b))
$update={
 $v=$t.Text.Trim()
 $m.Text=([string]$v.Length)+' caracteres. '+(CheckInput $v)
 $b.Enabled=($v.Length -ge 20 -and $v -notmatch '[^!-~]')
}
$t.Add_TextChanged($update)
& $update
if ($f.ShowDialog() -eq 'OK'){[Console]::Out.Write($t.Text.Trim())}
$t.Clear()
$f.Dispose()
"""


def main():
    p, account = detect()
    print("Dossier detecte :", p.parent)
    if p.exists():
        raise ValueError(
            "Fichier deja present au bon endroit. Aucun changement. Essayer Tester l'API dans Odoo."
        )
    import subprocess

    result = subprocess.run(
        ["powershell.exe", "-NoProfile", "-STA", "-Command", DIALOG],
        stdout=subprocess.PIPE,
    )
    if result.returncode:
        raise ValueError("Impossible d'ouvrir la fenetre.")
    if not result.stdout:
        print("Annule. Aucun changement.")
        return
    key = result.stdout.decode("ascii").strip()
    if not re.fullmatch(r"[!-~]{20,}", key):
        raise ValueError("Saisie non valide.")
    save(p, account, key.encode())
    print(
        "Configuration enregistree. Dans Odoo, ouvrir un module puis Resumes IA et Tester l'API."
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(
            "Arret :", e if isinstance(e, (ValueError, OSError)) else type(e).__name__
        )
        sys.exit(1)
