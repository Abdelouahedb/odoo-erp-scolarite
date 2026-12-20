"""Import du lot contrôlé depuis le shell Odoo. Simulation par défaut."""

import os

if not __debug__:
    raise RuntimeError("Assertions obligatoires")
neutral = str(
    env["ir.config_parameter"].sudo().get_param("database.is_neutralized")
).lower() in ("true", "1")
if not (
    (env.cr.dbname == "ensiasd_final_rehearsal_01" and neutral)
    or (
        env.cr.dbname == "Projet_erp"
        and not neutral
        and os.getenv("ENS_FINAL_TARGET") == "Projet_erp"
    )
):
    raise RuntimeError("Cible non autorisée")
import csv
import hashlib
import itertools
import json
from collections import Counter
from pathlib import Path

from odoo import Command
from odoo.exceptions import ValidationError


def check(ok, message):
    if not ok:
        raise ValueError(message)


def migrate(env):
    db = env.cr.dbname

    root = Path(os.environ["ENS_DIR"])
    env = env(
        context=dict(
            env.context,
            lang="fr_FR",
            tracking_disable=True,
            mail_create_nosubscribe=True,
            no_reset_password=True,
        )
    )
    files = sorted((root.parent / "Nettoyage-final").glob("[1-7]_*.csv"))
    hashes = (root / "empreintes.txt").read_text(encoding="utf-8-sig").lower().split()
    check(
        len(files) == 7
        and [hashlib.sha256(p.read_bytes()).hexdigest() for p in files] == hashes,
        "Lot modifié",
    )

    def rows(n):
        with files[n - 1].open(encoding="utf-8-sig", newline="") as f:
            reader = csv.reader(f, delimiter=";")
            next(reader)
            for line, q, why, *v in reader:
                yield dict(origin=f"{n}/L{line}", quality=q, reason=why or False), v

    created = Counter()

    def one(records, context):
        check(
            len(records) == 1, context + " : " + str(len(records)) + " correspondances"
        )
        return records

    def put(kind, key, vals):
        model = env["ens." + kind]
        rec = model.search([(k, "=", vals[k]) for k in key.split()])
        if not rec:
            created[kind] += 1
            return model.create(vals)
        one(rec, kind)
        for field, value in vals.items():
            actual = rec[field]
            typ = rec._fields[field].type
            if typ == "many2one":
                actual = actual.id
            if typ == "many2many":
                actual, value = sorted(actual.ids), sorted(value[0][2])
            if typ == "date" and actual:
                actual = str(actual)
            check(actual == value, f"Écart {kind} {field}, arrêt sans écrasement")
        return rec

    def counts():
        return {
            m: env[m].search_count([])
            for m in [
                "res.partner",
                "res.users",
                "slide.channel",
                "calendar.event",
                "mail.mail",
                "slide.channel.partner",
            ]
        }

    before = counts()
    tracks = {s: put("track", "name", dict(name=s)) for s in ["MGSI", "SDBDIA"]}
    channels = {c.name.split()[0]: c for c in env["slide.channel"].search([])}
    partners = env["res.partner"].search([])
    teachers = {}
    owners = {}
    students = {}
    courses = {}
    for src, (code, last, first, email, phone, assigned) in rows(2):
        keys = assigned.split(", ") if assigned else []
        if keys:
            contact = channels[keys[0]].user_id.partner_id
            check(
                all(channels[k].user_id.partner_id == contact for k in keys),
                "Responsable divergent",
            )
        else:
            contact = one(
                partners.filtered(lambda p: p.name and p.name.upper() == "PR. " + last),
                "Surveillance",
            )
        check(contact.name.upper() == "PR. " + last, src["origin"])
        name = "Pr. " + last + " " + first
        teachers[name] = put(
            "teacher",
            "code",
            dict(
                **src,
                name=name,
                code=code,
                partner_id=contact.id,
                email_source=email,
                phone_source=phone,
            ),
        )
        for k in keys:
            owners[k] = teachers[name]
    for src, (code, title, track, sem, hours) in rows(3):
        channel = channels[code]
        check(channel.name.startswith(track + "-"), code)
        courses[code] = put(
            "course",
            "code",
            dict(
                **src,
                code=code,
                name=channel.name,
                teacher_id=owners[code].id,
                track_id=tracks[track].id,
                channel_id=channel.id,
                semester=sem,
                hours=int(hours),
            ),
        )
    for src, (cne, last, first, birth, email, phone, track) in rows(1):
        name = first + " " + last
        matches = partners.filtered(
            lambda p: (
                (p.name or "").casefold() == name.casefold()
                or (email and (p.email or "").casefold() == email.casefold())
            )
        )
        if matches:
            partner = one(matches, src["origin"])
            check(
                partner.name.casefold() == name.casefold()
                and (partner.email or "").lower()
                == ("" if src["origin"] in ["1/L7", "1/L18"] else email.lower()),
                "Identité ambiguë " + src["origin"],
            )
        else:
            check(src["origin"] not in ["1/L2", "1/L19"], "Compte portail absent")
            partner = env["res.partner"].create(
                dict(
                    name=name,
                    email=email if src["origin"] not in ["1/L7", "1/L18"] else False,
                    phone=phone or False,
                )
            )
            created["partner"] += 1
        students[cne] = put(
            "student",
            "cne",
            dict(
                **src,
                name=name,
                cne=cne,
                partner_id=partner.id,
                track_id=tracks[track].id,
                birthday=birth or False,
                email_source=email,
                phone_source=phone or False,
            ),
        )

    def room(name):
        return one(partners.filtered(lambda p: p.name == name), name).id

    for src, (prof, key, day, start, end, location, kind, group) in rows(4):
        check(teachers[prof] == owners[key] and start < end, src["origin"])
        put(
            "schedule",
            "origin",
            dict(
                **src,
                name=key + " " + day + " " + start,
                course_id=courses[key].id,
                weekday=day,
                start_time=start,
                end_time=end,
                room_id=room(location),
                kind=kind,
                cohort=group or False,
            ),
        )
    for n, kind in [(5, "Contrôle"), (6, "Examen")]:
        for src, (track, key, date, time, location, people) in rows(n):
            check(courses[key].track_id == tracks[track], src["origin"])
            put(
                "assessment",
                "origin",
                dict(
                    **src,
                    name=kind + " " + key,
                    kind=kind,
                    course_id=courses[key].id,
                    exam_date=date,
                    start_time=time,
                    room_id=room(location),
                    supervisor_ids=[
                        Command.set([teachers[p].id for p in people.split(", ")])
                    ],
                ),
            )
    states = {
        "Calcul vérifié": "checked",
        "À confirmer": "review",
        "Absent": "absent",
        "En attente": "pending",
    }
    for src, (cne, key, cc, exam, final, state) in rows(7):
        grade = put(
            "grade",
            "student_id course_id",
            dict(
                **src,
                name=key + " " + src["origin"],
                student_id=students[cne].id,
                course_id=courses[key].id,
                state=states[state],
                has_cc=bool(cc),
                has_exam=bool(exam),
                cc=float(cc or 0),
                exam=float(exam or 0),
            ),
        )
        check(
            (bool(final) == (grade.has_cc and grade.has_exam))
            and (not final or abs(grade.final - float(final)) < 0.001),
            src["origin"],
        )
    env.flush_all()
    totals = {}
    for kind, count in dict(
        track=2, teacher=9, course=10, student=34, schedule=40, assessment=20, grade=170
    ).items():
        model = env["ens." + kind]
        totals[kind] = model.search_count([])
        check(totals[kind] == count, kind)
        model.get_view(view_type="list")
    grades = env["ens.grade"].search([])
    status = Counter(grades.mapped("state"))
    check(
        status == dict(checked=157, review=8, pending=4, absent=1),
        "Répartition des notes",
    )
    check(len(grades.filtered(lambda g: g.has_cc and g.has_exam)) == 165, "Finales")
    check(
        all(not grades._fields[k].aggregator for k in ("cc", "exam", "final")),
        "Agrégation numérique active",
    )
    check(
        all(
            g.result in ("Absent", "En attente")
            for g in grades
            if g.state in ("pending", "absent")
        ),
        "Affichage manquant",
    )
    slots = env["ens.schedule"].search([])
    for a, b in itertools.combinations(slots, 2):
        if a.weekday == b.weekday and max(a.start_time, b.start_time) < min(
            a.end_time, b.end_time
        ):
            check(
                a.room_id != b.room_id
                and a.course_id.teacher_id != b.course_id.teacher_id,
                "Conflit",
            )
    for u in [
        channels["MGSI-M232"].user_id,
        one(env["res.users"].search([("share", "=", True)], limit=1), "Portail"),
    ]:
        access = env["ens.grade"].with_user(u)
        if u.share or not u.has_group("ensiasd_scolarite.group_professor"):
            check(not access.has_access("read"), "Lecture non autorisée")
        else:
            check(
                set(access.search([]).ids)
                == set(
                    grades.filtered(
                        lambda g: g.course_id.teacher_id.partner_id == u.partner_id
                    ).ids
                ),
                "Filtrage professeur",
            )
    for change in [dict(cc=25), dict(course_id=courses["SDBDIA-M231"].id)]:
        try:
            with env.cr.savepoint():
                grades.filtered(
                    lambda g: g.state == "checked" and g.course_id.code == "MGSI-M232"
                )[:1].write(change)
        except ValidationError:
            continue
        raise ValueError("Contrainte non appliquée")
    after = counts()
    check(
        all(before[k] == after[k] for k in before if k != "res.partner"),
        "Effet de bord",
    )
    check(
        after["res.partner"] - before["res.partner"] == created["partner"]
        and created["partner"] in (32, 0),
        "Contacts inattendus",
    )
    print(
        json.dumps(
            dict(
                database=db,
                created=created,
                totals=totals,
                grades=status,
                before=before,
                after=after,
            )
        )
    )
    if os.environ.get("ENS_MODE") == "commit":
        env.cr.commit()
    else:
        env.cr.rollback()


migrate(env)
