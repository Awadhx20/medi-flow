from odoo import fields, models
from odoo.exceptions import UserError


class ClinicVisit(models.Model):
    _name = 'clinic.visit'
    _description = 'Clinic Visit'

    appointment_id = fields.Many2one(
        'clinic.appointment',
        string='Appointment',
        required=True,
        ondelete='restrict'
    )

    patient_id = fields.Many2one(
        'clinic.patient',
        string='Patient',
        related='appointment_id.patient_id',
        store=True,
        readonly=True
    )

    doctor_id = fields.Many2one(
        'clinic.doctor',
        string='Doctor',
        related='appointment_id.doctor_id',
        store=True,
        readonly=True
    )

    appointment_state = fields.Selection(
        related='appointment_id.state',
        readonly=True,
    )

    def write(self, values):
        if 'appointment_id' in values:
            if any(visit.appointment_id.id != values['appointment_id'] for visit in self):
                raise UserError("A visit cannot be linked to a different appointment.")
        return super().write(values)

    def action_view_previous_visits(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Previous Visits',
            'res_model': 'clinic.visit',
            'view_mode': 'list,form',
            'domain': [
                ('patient_id', '=', self.patient_id.id),
                ('appointment_state', '=', 'done'),
                ('id', '!=', self.id),
            ],
            'context': {'create': False},
        }

    def action_print_prescription(self):
        self.ensure_one()
        prescription = self.prescription_ids
        if not prescription or not prescription.line_ids:
            raise UserError("Add and save at least one medicine before printing.")
        return self.env.ref('medi_flow.action_report_clinic_prescription').report_action(prescription, config=False)

    def action_complete_visit(self):
        self.ensure_one()
        self.appointment_id.action_complete()
        return True

    visit_date = fields.Date(
        string='Visit Date',
        default=fields.Date.context_today,
        required=True
    )

    notes = fields.Text(string='Visit Notes')

    _unique_appointment_visit = models.Constraint(
        'UNIQUE(appointment_id)',
        'An appointment can have only one visit.'
    )

    chief_complaint = fields.Text(
        string='Chief Complaint',
        help="The main reason for the patient's visit."
    )

    symptoms = fields.Text(
        string='Symptoms',
        help='Symptoms reported by the patient.'
    )

    diagnosis = fields.Text(
        string='Diagnosis',
        help='Doctor diagnosis.'
    )

    treatment_plan = fields.Text(
        string='Treatment Plan',
        help='Recommended treatment plan.'
    )
    prescription_ids = fields.One2many(
        'clinic.prescription',
        'visit_id',
        string='Prescription'
    )