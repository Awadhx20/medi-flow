from odoo import fields, models


class ClinicPrescription(models.Model):
    _name = 'clinic.prescription'
    _description = 'Clinic Prescription'

    visit_id = fields.Many2one(
        'clinic.visit',
        string='Clinic Visit',
        required=True,
        ondelete='restrict'
    )

    prescription_date = fields.Date(
        string='Prescription Date',
        default=fields.Date.context_today,
        required=True
    )

    notes = fields.Text(
        string='Prescription Notes'
    )

    _unique_visit_prescription = models.Constraint(
        'UNIQUE(visit_id)',
        'A visit can have only one prescription.'
    )
    line_ids = fields.One2many(
        'clinic.prescription.line',
        'prescription_id',
        string='Medicines'
    )