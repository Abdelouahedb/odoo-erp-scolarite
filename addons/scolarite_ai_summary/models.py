from markupsafe import Markup
from odoo import fields, models
from odoo.exceptions import AccessError, UserError
from . import engine, gemini


class CachedSummary(models.Model):
    _name = 'ens.pdf.summary'
    _description = 'Cache privé des résumés PDF'
    # Aucun droit RPC direct. Les données sont servies après vérification du support.
    _rec_name = 'fingerprint'
    fingerprint = fields.Char(required=True, index=True)
    payload = fields.Json(required=True)
    _fingerprint = models.Constraint('UNIQUE(fingerprint)', 'Résumé déjà enregistré')


class Course(models.Model):
    _inherit = 'ens.course'

    summary_html = fields.Html(compute='_summary_html', string='Fiches de révision')

    ai_html = fields.Html(compute='_summary_html')
    ai_state = fields.Selection([('new','Nouveau'),('preview','Aperçu'),('done','Disponible')], compute='_summary_html')

    api_status = fields.Char(compute='_compute_api_status', groups='base.group_system')

    def _compute_api_status(self):
        self.api_status = gemini.status()[1] if self.env.cr.dbname in ('ensiasd_final_rehearsal_01','Projet_erp') else 'Désactivée'

    def action_check_api(self):
        self.ensure_one()
        if not self.env.user.has_group('base.group_system'):
            raise AccessError('Contrôle réservé aux administrateurs.')
        self.check_access('read')
        if self.env.cr.dbname not in ('ensiasd_final_rehearsal_01','Projet_erp'):
            raise UserError('Base non autorisée.')
        try:
            gemini.generate([{'page': 1, 'text': 'Un ERP centralise les données de plusieurs services dans une base commune. Il réduit les doubles saisies et facilite la coordination.'}])
        except ValueError as exc:
            raise UserError(str(exc)) from exc
        self.invalidate_recordset(['api_status'])
        return {'type':'ir.actions.client','tag':'reload'}

    def _materials(self):
        self.ensure_one()
        self.check_access('read')
        user = self.env.user
        if not (self.env.su or user.has_group('base.group_system') or (
                user.has_group('ensiasd_scolarite.group_professor')
                and self.teacher_id.partner_id == user.partner_id)):
            raise AccessError('Ce module ne vous est pas attribué.')
        return self.env['slide.slide'].sudo().search([
            ('channel_id','=',self.channel_id.id),('slide_category','=','document'),
            ('source_type','=','local_file'),('slide_type','=','pdf')],order='sequence,id')

    def _summary_html(self):
        for c in self:
            cards=[]
            ai=[]
            c.ai_state='new'
            for slide in c._materials():
                try:
                    cards.append(slide._summary_card(False, mode='local'))
                    state, content=slide._summary_card(False, mode='ai')
                    c.ai_state=state
                    ai.append(content)
                except UserError as exc:
                    cards.append(Markup('<p>%s</p>') % str(exc))
            c.ai_html=Markup('<hr/>').join(ai) if ai else 'Aucun PDF exploitable pour ce cours.'
            c.summary_html=Markup('<hr/>').join(cards) if cards else 'Aucun PDF local dans ce cours.'

    def action_gemini(self):
        self.ensure_one()
        slides=self._materials()
        if self.env.cr.dbname not in ('ensiasd_final_rehearsal_01','Projet_erp'):
            raise UserError('Gemini est configuré uniquement sur les bases autorisées.')
        if len(slides)!=1:
            raise UserError('La démonstration Gemini traite un seul PDF par module.')
        slides._summary_card(False, use_gemini=True)
        self.invalidate_recordset(['summary_html','ai_html','ai_state'])
        return {'type':'ir.actions.client','tag':'reload'}

    def action_summarize(self):
        self.ensure_one()
        slides=self._materials()
        if not slides:
            raise UserError('Ajoutez un document PDF local au cours eLearning.')
        if len(slides)>10:
            raise UserError('Ce cours dépasse la limite de dix documents par traitement.')
        for slide in slides:
            slide._summary_card(True)
        self.invalidate_recordset(['summary_html','ai_html','ai_state'])
        return {'type':'ir.actions.client','tag':'reload'}


REVIEWED_PDFS = {(4, 1): '51d484598af49c28b1d9a8ce43e4d8bf7e7b5b10', (5, 2): 'd11dc714aed77f5dd085302152d416b18c0b0e2e', (3, 3): 'cf56e5ca5fa42988c9e22e83f6282519cafb765f', (7, 4): 'cbdf291388bfbf8763db77b9c5bfc4b001c02cf2', (6, 5): '1994d53ee3f063f8d95029f452db9da0584fcf98'}

REVIEWED_PDFS.update({(1, 6): 'c1d352f0e064078521e2abfb507b3683826b9b99', (10, 7): 'dd274b1f8eddd22ebfec7ae59bcb94531e6ab510', (9, 8): '89370d444b134d4949a1f91ac84e0c24519397be', (8, 9): '36ad2a005749ac8e456c787d318be76794baecb9', (2, 10): '42fdea05e72bbf0b02a0593696fc8f2cd0aae33e'})

class Material(models.Model):
    _inherit='slide.slide'

    def _reviewed_pdf(self, checksum=None):
        self.ensure_one()
        if self.env.cr.dbname not in ('ensiasd_final_rehearsal_01','Projet_erp'):
            return False
        expected = REVIEWED_PDFS.get((self.id, self.channel_id.id))
        if not expected:
            return False
        if not checksum:
            checksum = self.env['ir.attachment'].sudo().search([
                ('res_model','=','slide.slide'),('res_id','=',self.id),
                ('res_field','=','binary_content'),('mimetype','=','application/pdf')],limit=1).checksum
        return checksum == expected

    def _summary_card(self, generate=False, use_gemini=False, mode="both"):
        self.ensure_one()
        att=self.env['ir.attachment'].sudo().search([
            ('res_model','=','slide.slide'),('res_id','=',self.id),
            ('res_field','=','binary_content'),('mimetype','=','application/pdf')],limit=1)
        if not att or not att.checksum:
            raise UserError('Le fichier PDF est absent ou son format est invalide.')
        student = mode == 'student'
        if student and not self._reviewed_pdf(att.checksum):
            raise UserError('Ce PDF doit être vérifié avant une nouvelle génération IA.')
        repeated=self.env['ir.attachment'].sudo().search_count([
            ('res_model','=','slide.slide'),('res_field','=','binary_content'),
            ('checksum','=',att.checksum)],limit=2)>1
        key=engine.VERSION+'-'+att.checksum
        cache=self.env['ens.pdf.summary'].sudo()
        entry=cache.search([('fingerprint','=',key)],limit=1)
        if generate and not entry:
            if att.file_size>12*1024**2:
                raise UserError('Le PDF dépasse 12 Mo.')
            try:
                data=engine.summarize(engine.extract(att.raw))
            except ValueError as exc:
                raise UserError(str(exc)) from exc
            entry=cache.create({'fingerprint':key,'payload':data})
        if use_gemini and not entry:
            raise UserError('Générez et relisez les extraits locaux avant de les transmettre.')
        remote_key=gemini.VERSION+str(self.id)+'-'+key
        if student:
            remote_key='portal-%s-' % self.env.uid + remote_key
            self.env.cr.execute('SELECT pg_try_advisory_xact_lock(%s, %s)', (self.env.uid, self.id))
            if not self.env.cr.fetchone()[0]:
                raise UserError('Génération en cours. Réessayez dans un instant.')
        sheet=cache.search([('fingerprint','=',remote_key)],limit=1)
        already_saved=bool(sheet)
        if use_gemini and not sheet:
            try:
                answer=gemini.generate(entry.payload['points'])
            except ValueError as exc:
                raise UserError(str(exc)) from exc
            sheet=cache.create({'fingerprint':remote_key,'payload':{'answer':answer}})
        card=Markup('<section><h4>%s</h4>') % self.name
        if repeated:
            card+=Markup('<p class="alert alert-warning">Ce PDF est utilisé dans plusieurs supports. Vérifiez que son sujet correspond au module.</p>')
        if mode=='ai' and not entry:
            return 'new',card+Markup('<p>Préparez une fiche de révision avec synthèse, définitions, questions et QCM corrigé.</p></section>')
        if not entry:
            return card+Markup('<p>Résumé non généré pour cette version du PDF.</p></section>')
        if mode=='ai' and not sheet:
            preview=Markup('<h5>Passages à vérifier avant envoi</h5>')
            for point in entry.payload['points']:
                preview+=Markup('<p><strong>p. %s</strong> · %s</p>') % (point['page'],point['text'])
            return 'preview',card+preview+Markup('</section>')
        if sheet and mode!='local':
            card+=Markup('<h5>Fiche de révision générée par IA</h5><p>Générée à partir des extraits. Vérifiez les réponses avec le document original.</p>')
            if student:
                card+=Markup('<p><strong>%s</strong></p>') % ('Fiche personnelle enregistrée' if already_saved else 'Nouvelle génération IA')
            for line in sheet.payload['answer'].splitlines():
                card+=Markup('<div>%s</div>') % line if line else Markup('<br/>')
            if student:
                return card+Markup('</section>')
            if mode=='ai':
                return 'done',card+Markup('</section>')
            card+=Markup('<hr/>')
        data=entry.payload
        card+=Markup('<h5>%s</h5><p>%s pages · Extraits sélectionnés par TextRank</p><p><strong>Notions clés</strong> · %s</p><ol>') % (data['title'],data['pages'],data['keywords'])
        for p in data['points']:
            heading=Markup('<strong>%s</strong><br/>') % p['heading'] if p.get('heading') else Markup('')
            card+=Markup('<li class="mb-3">%s%s <strong>· p. %s</strong></li>') % (heading,p['text'],p['page'])
        return card+Markup('</ol></section>')
