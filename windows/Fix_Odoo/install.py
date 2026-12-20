import configparser
import hashlib
import json
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

here = Path(__file__).resolve().parent
mods = ("ensiasd_scolarite", "scolarite_ai_summary")


def check(ok, msg):
    if not ok:
        raise RuntimeError(msg)


def verify_source(folder, expected):
    """Ne copier que les fichiers déclarés, même si le dépôt contient des notes locales."""
    for name, digest in expected.items():
        path = folder / name
        check(
            path.is_file() and path.resolve().is_relative_to(folder.resolve()),
            "Fichier absent ou externe : " + name,
        )
        check(
            hashlib.sha256(path.read_bytes()).hexdigest() == digest,
            "Fichier modifie : " + name,
        )


def inventory(folder):
    return {
        p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in folder.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts and p.name != "README.md"
    }


def config(raw, addons):
    text = raw.decode("utf-8-sig")
    pattern = r"(?im)^([ \t]*addons_path[ \t]*=[ \t]*)([^\r\n]*)"
    match = re.findall(pattern, text)
    check(
        len(match) == 1 and match[0][1].strip(),
        "Ligne addons_path absente ou multiple.",
    )
    paths = [s.strip() for s in match[0][1].split(",") if s.strip()]
    check("," not in str(addons), "Chemin incompatible.")
    paths = [str(addons)] + [s for s in paths if Path(s) != addons]
    return re.sub(pattern, lambda m: m[1] + ",".join(paths), text).encode("utf-8")


def probe(server, conf, addons):
    sys.path.insert(0, str(server))
    import odoo.cli
    import odoo.modules.module as module
    import odoo.tools

    odoo.tools.config.parse_config(
        ["-c", str(conf), "--no-http", "--max-cron-threads=0", "--logfile="]
    )
    module.initialize_sys_path()
    for name in mods:
        path = module.get_module_path(name)
        check(
            path and Path(path).resolve() == (addons / name).resolve(),
            "Module introuvable ou en double : " + name,
        )
        module.load_openerp_module(name)
        print("Import OK", name)
    import odoo.addons.ensiasd_scolarite.models as models

    check(
        any(getattr(x, "_name", None) == "ens.student" for x in vars(models).values()),
        "ens.student absent",
    )
    print("Modele ens.student present.")


def service(action):
    subprocess.run(
        [
            "powershell.exe",
            "-NoProfile",
            "-NonInteractive",
            "-Command",
            "$ErrorActionPreference='Stop'; "
            + action
            + "-Service -Name 'odoo-server-19.0'",
        ],
        check=True,
    )


def install(server, conf, simulate=False):
    expected = json.loads((here / "files.json").read_text())
    verify_source(here.parents[1] / "addons", expected)
    raw = conf.read_bytes()
    settings = configparser.RawConfigParser()
    settings.read_string(raw.decode("utf-8-sig"))
    port = settings.getint("options", "http_port", fallback=8069)
    target = (
        server.parent
        / (
            "ENSIASD_"
            + hashlib.sha256((here / "files.json").read_bytes()).hexdigest()[:10]
        )
        / "addons"
    )
    check(not target.parent.is_symlink() and not target.is_symlink(), "Lien inattendu.")
    updated = config(raw, target)
    if not target.exists():
        target.mkdir(parents=True)
        for n in expected:
            (target / n).parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(here.parents[1] / "addons" / n, target / n)
    check(
        inventory(target) == expected,
        "Dossier cible modifie, intervention manuelle necessaire.",
    )
    print("Modules copies dans", target, flush=True)
    with tempfile.TemporaryDirectory(dir=conf.parent) as temp:
        trial = Path(temp) / "odoo.conf"
        trial.write_bytes(updated)
        subprocess.run(
            [
                sys.executable,
                "-I",
                "-B",
                str(Path(__file__).resolve()),
                "--probe",
                str(server),
                str(trial),
                str(target),
            ],
            cwd=server,
            check=True,
        )
        if simulate:
            return updated
        backup = conf.with_name(
            "odoo.conf.ensiasd-" + time.strftime("%Y%m%d-%H%M%S") + ".bak"
        )
        with backup.open("xb") as f:
            f.write(raw)
        print("Sauvegarde", backup, flush=True)
        check(conf.read_bytes() == raw, "Configuration modifiee entre-temps.")
        service("Stop")
        try:
            conf.write_bytes(updated)
            service("Start")
            for i in range(45):
                try:
                    with socket.create_connection(("127.0.0.1", port), timeout=1):
                        break
                except OSError:
                    time.sleep(1)
            else:
                raise RuntimeError("Odoo ne repond pas sur le port local.")
        except BaseException:
            conf.write_bytes(raw)
            print("Configuration initiale retablie.")
            service("Restart")
            raise
        print("Installation terminee. Odoo repond sur le port", port)
        print(
            "Ouvrir Projet_erp, actualiser avec Ctrl+F5 et tester Scolarite > Etudiants."
        )


if __name__ == "__main__":
    if sys.argv[1] == "--probe":
        probe(*map(Path, sys.argv[2:]))
    elif sys.argv[1] == "--install":
        install(*map(Path, sys.argv[2:]))
