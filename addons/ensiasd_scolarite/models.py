from odoo import api, fields, models
from odoo.exceptions import ValidationError, AccessError
from decimal import Decimal, ROUND_HALF_UP


class Source(models.AbstractModel):
    _name = 'ens.source'
    _description = 'Origine Excel'
    name = fields.Char(required=True)
    origin = fields.Char(string='Ligne source', required=True)
    quality = fields.Char(string='Origine décision', required=True)
    reason = fields.Char(string='Justification')


class Track(models.Model):
    _name = 'ens.track'
    course_ids = fields.One2many('ens.course', 'track_id')
    student_ids = fields.One2many('ens.student', 'track_id')
    _description = 'Filière'
    name = fields.Char(required=True)
    _unique_name = models.Constraint('UNIQUE(name)', 'Filière déjà présente')


class Student(models.Model):
    _name = 'ens.student'
    grade_ids = fields.One2many('ens.grade', 'student_id')
    _inherit = 'ens.source'
    _description = 'Étudiant'

    @api.model
    def _portal_results(self):
        user = self.env.user
        if not user.has_group('base.group_portal'):
            return False
        student = self.sudo().search([('partner_id','=',user.partner_id.id)], limit=1)
        if not student:
            return False
        grades = self.env['ens.grade'].sudo().search([
            ('student_id','=',student.id), ('state','=','checked'),
            ('has_cc','=',True), ('has_exam','=',True)], order='course_id')
        return dict(student=student.name, track=student.track_id.name,
                    marks=[(g.course_id.name, g.cc, g.exam, g.final) for g in grades])

    cne = fields.Char(required=True, index=True)
    partner_id = fields.Many2one('res.partner', required=True, ondelete='restrict')
    track_id = fields.Many2one('ens.track', required=True, ondelete='restrict')
    birthday = fields.Date(groups='base.group_system')
    email_source = fields.Char(groups='base.group_system')
    phone_source = fields.Char(groups='base.group_system')
    _cne = models.Constraint('UNIQUE(cne)', 'CNE déjà présent')
    _partner = models.Constraint('UNIQUE(partner_id)', 'Contact déjà lié')


class Teacher(models.Model):
    _name = 'ens.teacher'
    course_ids = fields.One2many('ens.course', 'teacher_id')
    _inherit = 'ens.source'
    _description = 'Professeur'
    code = fields.Char(required=True)
    partner_id = fields.Many2one('res.partner', required=True, ondelete='restrict')
    email_source = fields.Char(groups='base.group_system')
    phone_source = fields.Char(groups='base.group_system')
    _code = models.Constraint('UNIQUE(code)', 'Matricule déjà présent')
    _partner = models.Constraint('UNIQUE(partner_id)', 'Professeur déjà lié')


class Course(models.Model):
    _name = 'ens.course'
    grade_ids = fields.One2many('ens.grade', 'course_id')
    assessment_ids = fields.One2many('ens.assessment', 'course_id')
    schedule_ids = fields.One2many('ens.schedule', 'course_id')
    _inherit = 'ens.source'
    _description = 'Module'
    syllabus = fields.Text(string='Objectifs et contenu pédagogique')

    def write(self, vals):
        if not self.env.su and not self.env.user.has_group('base.group_system') and set(vals) - {'syllabus'}:
            raise AccessError('Seul le contenu pédagogique est modifiable.')
        return super().write(vals)

    code = fields.Char(required=True)
    track_id = fields.Many2one('ens.track', required=True, ondelete='restrict')
    teacher_id = fields.Many2one('ens.teacher', required=True, ondelete='restrict')
    channel_id = fields.Many2one('slide.channel', required=True, ondelete='restrict')
    semester = fields.Char(required=True)
    hours = fields.Integer(required=True)
    _code = models.Constraint('UNIQUE(code)', 'Code déjà présent')
    _channel = models.Constraint('UNIQUE(channel_id)', 'Cours déjà lié')
    _hours = models.Constraint('CHECK(hours>0)', 'Volume horaire invalide')


class Schedule(models.Model):
    _name = 'ens.schedule'
    _inherit = 'ens.source'
    _description = 'Créneau hebdomadaire'
    course_id = fields.Many2one('ens.course', required=True, ondelete='restrict')
    room_id = fields.Many2one('res.partner', required=True, ondelete='restrict')
    weekday = fields.Char(required=True)
    start_time = fields.Char(required=True)
    end_time = fields.Char(required=True)
    kind = fields.Char(required=True)
    cohort = fields.Char()
    _time = models.Constraint('CHECK(start_time < end_time)', 'Durée invalide')
    _key = models.Constraint('UNIQUE(origin)', 'Ligne déjà chargée')


class Assessment(models.Model):
    _name = 'ens.assessment'
    _inherit = 'ens.source'
    _description = 'Évaluation'
    course_id = fields.Many2one('ens.course', required=True, ondelete='restrict')
    room_id = fields.Many2one('res.partner', required=True, ondelete='restrict')
    exam_date = fields.Date(required=True)
    start_time = fields.Char(required=True)
    kind = fields.Char(required=True)
    supervisor_ids = fields.Many2many('ens.teacher')
    _key = models.Constraint('UNIQUE(kind,course_id,exam_date,start_time)', 'Évaluation déjà chargée')


class Grade(models.Model):
    _name = 'ens.grade'
    _inherit = 'ens.source'
    _description = 'Note'
    student_id = fields.Many2one('ens.student', required=True, ondelete='restrict')
    course_id = fields.Many2one('ens.course', required=True, ondelete='restrict')
    state = fields.Selection([('checked','Calcul vérifié'),('review','À confirmer'),
                              ('pending','En attente'),('absent','Absent')], required=True)
    cc = fields.Float(digits=(5,2), aggregator=False)
    exam = fields.Float(digits=(5,2), aggregator=False)
    has_cc = fields.Boolean()
    has_exam = fields.Boolean()
    final = fields.Float(compute='_compute_final', store=True, digits=(5,2), aggregator=False)
    result = fields.Char(compute='_compute_final', store=True)
    _pair = models.Constraint('UNIQUE(student_id,course_id)', 'Note déjà présente')

    @api.depends('cc','exam','has_cc','has_exam','state')
    def _compute_final(self):
        for g in self:
            if g.has_cc and g.has_exam:
                score = (Decimal(str(g.cc))*4 + Decimal(str(g.exam))*6)/10
                g.final = float(score.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))
                g.result = ('Provisoire ' if g.state=='review' else '') + f'{g.final:.2f}'
            else:
                g.final = False
                g.result = 'Absent' if g.state=='absent' else 'En attente'

    @api.constrains('student_id','course_id','cc','exam','has_cc','has_exam','state')
    def _validate_grade(self):
        for g in self:
            if g.student_id.track_id != g.course_id.track_id:
                raise ValidationError('Filières incompatibles')
            if not (0 <= g.cc <= 20 and 0 <= g.exam <= 20):
                raise ValidationError('Note hors barème')
            if (g.has_cc and g.has_exam) != (g.state in ('checked','review')) or (g.state=='absent' and g.has_exam):
                raise ValidationError('Statut incompatible avec les composantes')


    @api.onchange('has_cc', 'has_exam')
    def _on_components(self):
        if not self.has_cc:
            self.cc = 0
        if not self.has_exam:
            self.exam = 0
        if self.has_cc and self.has_exam:
            if self.state in ('pending', 'absent'):
                self.state = 'review'
        elif self.state != 'absent' or self.has_exam:
            self.state = 'pending'

    def write(self, vals):
        allowed = {'has_cc','has_exam','cc','exam','state'}
        if set(vals) - allowed and not self.env.su:
            raise ValidationError('Identité et provenance protégées.')
        if not self.env.su and not self.env.user.has_group('base.group_system'):
            self.check_access('write')
            self.ensure_one()
            if vals.get('has_cc', self.has_cc) and vals.get('has_exam', self.has_exam):
                vals = dict(vals, state='review')
        return super().write(vals)

    @api.constrains('has_cc','has_exam','cc','exam')
    def _check_missing(self):
        for g in self:
            if (not g.has_cc and g.cc) or (not g.has_exam and g.exam):
                raise ValidationError('Une composante non renseignée doit rester vide.')
