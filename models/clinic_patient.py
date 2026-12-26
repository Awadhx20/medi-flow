from odoo import models,fields,api
from odoo.exceptions import ValidationError,UserError
import logging
_logger = logging.getLogger(__name__)
class ClinicPatient(models.Model):
    _inherit ="res.partner"


    is_patient=fields.Boolean(string="is patent",default=False)
    patient_code = fields.Char(string="Patient Code",  readonly=True ,copy=False) 
    age=fields.Integer(string='Patent Age' ,compute="_compute_age")
    birth_date=fields.Date(string="Birth date" )
    gender = fields.Selection(
        [
            ("male", "Male"),
            ("female", "Female"),
        ],
        string="Gender"
    )
    blood_type = fields.Selection(
        [
            ("o+", "O+"),
            ("o-", "O-"),
            ("a+", "A+"),
            ("a-", "A-"),
            ("b+", "B+"),
            ("b-", "B-"),
            ("ab+", "AB+"),
            ("ab-", "AB-"),
        ],
        string="Blood Type"
    )



    @api.constrains('birth_date', 'is_patient')
    def _check_patient_birth_date(self):
        for rec in self:
            if rec.is_patient and not rec.birth_date:
                raise ValidationError(
                    "Please enter patient's birth date!"
                )

    @api.depends('birth_date', 'is_patient')
    def _compute_age(self):
        today = fields.Date.today()

        for rec in self:
            if not rec.is_patient or not rec.birth_date:
                rec.age = 0
                continue

            age = today.year - rec.birth_date.year
            rec.age = age



    @api.model_create_multi
    def create(self, vals_list):
        for rec in vals_list:
            if not rec.get('patient_code'):
                sequence_model = self.env['ir.sequence']

                _logger.info("Sequence count: %s", sequence_model.search_count([
                    ('code', '=', 'clinic.patient')
                ]))

                sequence = sequence_model.next_by_code('clinic.patient')

                _logger.info("Sequence result: %s", sequence)
                if not sequence:
                    raise UserError("Patient sequence is not configured!")

                rec['patient_code'] = sequence

        return super().create(vals_list)




        

   
