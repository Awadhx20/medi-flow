
from odoo import models, fields, api
from odoo.exceptions import ValidationError, UserError


class ClinicAppointment(models.Model):
    _name = 'clinic.appointment'
    _description = 'Clinic Appointment'

    patient_id = fields.Many2one(
        'clinic.patient',
        string='Patient',
        required=True
    )

    doctor_id = fields.Many2one(
        'clinic.doctor',
        string='Doctor',
        required=True
    )

    appointment_date = fields.Date(
        string='Appointment Date',
        default=fields.Date.today,
        required=True
    )

    start_time = fields.Float(
        string='Start Time',
        required=True
    )

    end_time = fields.Float(
        string='End Time',
        required=True
    )

    state = fields.Selection(
        [
            ('draft', 'Draft'),
            ('confirmed', 'Confirmed'),
            ('checked_in', 'Checked In'),
            ('in_consultation', 'In Consultation'),
            ('done', 'Done'),
            ('cancelled', 'Cancelled'),
        ],
        string='Status',
        default='draft',
        required=True
    )

    notes = fields.Text(
        string='Notes'
    )

    # --------------------------------------------------
    # 1. Validate Appointment Time
    # --------------------------------------------------

    @api.constrains('start_time', 'end_time')
    def _check_appointment_time(self):
        for rec in self:

            if not (0 <= rec.start_time < 24):
                raise ValidationError(
                    "Invalid start time."
                )

            if not (0 < rec.end_time <= 24):
                raise ValidationError(
                    "Invalid end time."
                )

            if rec.end_time <= rec.start_time:
                raise ValidationError(
                    "End time must be greater than start time."
                )

    # --------------------------------------------------
    # 2. Validate Doctor Working Schedule
    # --------------------------------------------------

    @api.constrains(
        'doctor_id',
        'appointment_date',
        'start_time',
        'end_time'
    )
    def _check_doctor_schedule(self):

        days = {
            0: 'monday',
            1: 'tuesday',
            2: 'wednesday',
            3: 'thursday',
            4: 'friday',
            5: 'saturday',
            6: 'sunday',
        }

        for rec in self:

            day = fields.Date.to_date(
                rec.appointment_date
            ).weekday()

            schedule = self.env[
                'clinic.doctor.schedule'
            ].search([
                ('doctor_id', '=', rec.doctor_id.id),
                ('day_of_week', '=', days[day]),
                ('start_time', '<=', rec.start_time),
                ('end_time', '>=', rec.end_time),
            ], limit=1)

            if not schedule:
                raise ValidationError(
                    "The appointment is outside the doctor's working hours."
                )

    # --------------------------------------------------
    # 3. Prevent Doctor Appointment Overlap
    # --------------------------------------------------

    @api.constrains(
        'doctor_id',
        'appointment_date',
        'start_time',
        'end_time',
        'state'
    )
    def _check_doctor_appointment_overlap(self):

        for rec in self:

            overlapping = self.env[
                'clinic.appointment'
            ].search([
                ('doctor_id', '=', rec.doctor_id.id),
                ('appointment_date', '=', rec.appointment_date),
                ('id', '!=', rec.id),
                ('state', '!=', 'cancelled'),
                ('start_time', '<', rec.end_time),
                ('end_time', '>', rec.start_time),
            ], limit=1)

            if overlapping:
                raise ValidationError(
                    "Doctor already has an appointment at this time."
                )

    # --------------------------------------------------
    # 4. Prevent Patient Booking with Same Doctor
    #    More Than Once on the Same Day
    # --------------------------------------------------

    @api.constrains(
        'patient_id',
        'doctor_id',
        'appointment_date',
        'state'
    )
    def _check_patient_daily_appointment(self):

        for rec in self:

            existing = self.env[
                'clinic.appointment'
            ].search([
                ('patient_id', '=', rec.patient_id.id),
                ('doctor_id', '=', rec.doctor_id.id),
                ('appointment_date', '=', rec.appointment_date),
                ('id', '!=', rec.id),
                ('state', '!=', 'cancelled'),
            ], limit=1)

            if existing:
                raise ValidationError(
                    "This patient already has an appointment "
                    "with this doctor on the same day."
                )

    # --------------------------------------------------
    # 5. Reschedule Appointment
    # --------------------------------------------------

    def action_reschedule_appointment(self):
        self.ensure_one()

        if self.state in ('done', 'cancelled'):
            raise UserError(
                "You cannot reschedule a completed or cancelled appointment."
            )

        wizard = self.env[
            'clinic.appointment.wizard'
        ].create({
            'appointment_id': self.id,
            'patient_id': self.patient_id.id,
            'doctor_id': self.doctor_id.id,
            'appointment_date': self.appointment_date,
        })

        return {
            'type': 'ir.actions.act_window',
            'name': 'Reschedule Appointment',
            'res_model': 'clinic.appointment.wizard',
            'res_id': wizard.id,
            'view_mode': 'form',
            'target': 'new',
            'view_id': self.env.ref(
                'medi_flow.view_clinic_appointment_wizard_form'
            ).id,
        }

    # --------------------------------------------------
    # 6. Appointment Workflow
    # --------------------------------------------------

    def action_confirm(self):
        for rec in self:

            if rec.state != 'draft':
                raise UserError(
                    "Only draft appointments can be confirmed."
                )

            rec.state = 'confirmed'

    def action_check_in(self):
        for rec in self:

            if rec.state != 'confirmed':
                raise UserError(
                    "Only confirmed appointments can be checked in."
                )

            rec.state = 'checked_in'

    def action_start_consultation(self):
        for rec in self:

            if rec.state != 'checked_in':
                raise UserError(
                    "Patient must check in first."
                )

            rec.state = 'in_consultation'

    def action_complete(self):
        for rec in self:

            if rec.state != 'in_consultation':
                raise UserError(
                    "Only appointments in consultation can be completed."
                )

            rec.state = 'done'

    def action_cancel(self):
        for rec in self:

            if rec.state in ('done', 'cancelled'):
                raise UserError(
                    "This appointment cannot be cancelled."
                )

            rec.state = 'cancelled'
