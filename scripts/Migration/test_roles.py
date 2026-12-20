"""Recette des droits Odoo. Les essais de notes sont annulés."""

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
from odoo import Command
from odoo.exceptions import AccessError, ValidationError

admin = env.ref("base.user_admin")
courses = env["ens.course"].search([])
teachers = courses.mapped("channel_id.user_id")
assert len(teachers) == 8 and all(
    not u.share and u.active and not u.has_group("base.group_system") for u in teachers
)
assert all(c.teacher_id.partner_id == c.channel_id.user_id.partner_id for c in courses)
group = env.ref("ensiasd_scolarite.group_professor")
assert not (group.user_ids - teachers)
if teachers - group.user_ids:
    group.write({"user_ids": [Command.link(u.id) for u in teachers - group.user_ids]})
env.flush_all()
grades = env["ens.grade"].search([])
assert len(grades.with_user(admin).search([])) == 170


def denied(fn):
    try:
        with env.cr.savepoint():
            fn()
    except (AccessError, ValidationError):
        return
    raise ValueError("Accès inattendu")


class Revert(Exception):
    pass


portals = env["res.users"].search([("share", "=", True)])
assert len(portals) == 2
for u in portals:
    portal = env["ens.student"].with_user(u)
    data = portal._portal_results()
    own = grades.filtered(
        lambda g: g.student_id.partner_id == u.partner_id and g.state == "checked"
    )
    assert data and len(own) == len(data["marks"]) and len(own) > 0
    assert sorted(data["marks"]) == sorted(
        (g.course_id.name, g.cc, g.exam, g.final) for g in own
    )
    denied(lambda: env["ens.grade"].with_user(u).search([]))
    denied(lambda: own[:1].with_user(u).write({"cc": 10}))
    print("Portail", u.id, len(own), "résultats personnels")
assert not env["ens.student"].with_user(env.ref("base.public_user"))._portal_results()
for u in teachers:
    own = courses.filtered(lambda c: c.teacher_id.partner_id == u.partner_id)
    other = courses - own
    assert not env["ens.student"].with_user(u)._portal_results()
    for model in ["course", "schedule", "assessment", "student", "grade"]:
        obj = env["ens." + model].with_user(u)
        obj.get_view(view_type="form")
        obj.get_view(view_type="list")
        visible = obj.search([])
        expected = (
            own
            if model == "course"
            else own.grade_ids.student_id
            if model == "student"
            else own[model + "_ids"]
        )
        assert set(visible.ids) == set(expected.ids), (
            u.id,
            model,
            len(visible),
            len(expected),
        )
    outsider = other.grade_ids[:1].with_user(u)
    denied(lambda: outsider.read(["cc"]))
    denied(lambda: outsider.write({"cc": 10}))
    denied(lambda: other[:1].with_user(u).write({"syllabus": "test"}))
    denied(lambda: own[:1].with_user(u).write({"hours": 12}))
    g = own.grade_ids.filtered(lambda g: g.state == "checked")[:1].with_user(u)
    denied(lambda: g.write({"origin": "test"}))
    denied(lambda: g.write({"exam": 21}))
    denied(lambda: g.student_id.read(["birthday"]))
    try:
        with env.cr.savepoint():
            c = own[:1].with_user(u)
            c.write({"syllabus": "test"})
            assert c.syllabus == "test"
            g.write({"cc": 10, "exam": 15, "state": "checked"})
            assert g.state == "review" and g.final == 13
            g.with_user(admin).write({"state": "checked"})
            assert g.state == "checked"
            raise Revert
    except Revert:
        pass
    print("Professeur", u.id, len(own), "modules", len(own.grade_ids), "notes")
assert grades.filtered(lambda g: g.origin == "7/L2").result == "17.25"
if os.environ.get("ENS_ROLES") == "apply":
    env.cr.commit()
else:
    env.cr.rollback()
print("OK")
