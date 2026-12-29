
from odoo import models, fields, api


class ClinicAppointmentSlotWizard(models.TransientModel):
    _name = 'clinic.appointment.slot.wizard'
    _description = 'Appointment Available Slot'
    _rec_name = 'name'

    name = fields.Char(
        string='Time Slot',
        compute='_compute_name'
    )

    wizard_id = fields.Many2one(
        'clinic.appointment.wizard',
        string='Booking Wizard',
        required=True,
        ondelete='cascade'
    )

    start_time = fields.Float(
        string='Start Time',
        required=True
    )

    end_time = fields.Float(
        string='End Time',
        required=True
    )

    is_selected = fields.Boolean(
        string='Select',
        default=False
    )

    @api.depends('start_time', 'end_time')
    def _compute_name(self):
        for rec in self:
            start = round(rec.start_time * 60)
            end = round(rec.end_time * 60)

            start_time = f'{start // 60:02d}:{start % 60:02d}'
            end_time = f'{end // 60:02d}:{end % 60:02d}'

            rec.name = f'{start_time} - {end_time}'
