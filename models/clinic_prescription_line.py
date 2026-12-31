from odoo import fields, models


class ClinicPrescriptionLine(models.Model):
    _name = 'clinic.prescription.line'
    _description = 'Prescription Line'

    prescription_id = fields.Many2one(
        'clinic.prescription',
        string='Prescription',
        required=True,
        ondelete='cascade'
    )

    medicine_name = fields.Char(
        string='Medicine',
        required=True
    )

    dosage = fields.Char(
        string='Dosage',
        required=True
    )

    frequency = fields.Char(
        string='Frequency',
        required=True
    )

    duration = fields.Char(
        string='Duration',
        required=True
    )

    instructions = fields.Text(
        string='Instructions'
    )


