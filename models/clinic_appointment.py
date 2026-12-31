
from odoo import models, fields, api
from odoo.exceptions import ValidationError, UserError


class ClinicAppointment(models.Model):
    _name = 'clinic.appointment'
    _description = 'Clinic Appointment'
    _rec_name = 'name'

    name = fields.Char(
        string='Appointment Reference',
        required=True,
        copy=False,
        readonly=True,
        default='New'
    )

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
        default=fields.Date.context_today,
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
            ('no_show', 'No Show'),
        ],
        string='Status',
        default='draft',
        required=True
    )

    notes = fields.Text(
        string='Notes'
    )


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


    @api.constrains(
        'doctor_id',
        'appointment_date',
        'start_time',
        'end_time',
        'state'
    )
    def _check_doctor_appointment_overlap(self):

        for rec in self:
            if rec.state in ('cancelled', 'no_show'):
                continue

            overlapping = self.env[
                'clinic.appointment'
            ].search([
                ('doctor_id', '=', rec.doctor_id.id),
                ('appointment_date', '=', rec.appointment_date),
                ('id', '!=', rec.id),
                ('state', 'not in', ['cancelled', 'no_show']),
                ('start_time', '<', rec.end_time),
                ('end_time', '>', rec.start_time),
            ], limit=1)

            if overlapping:
                raise ValidationError(
                    "Doctor already has an appointment at this time."
                )


    @api.constrains(
        'patient_id',
        'doctor_id',
        'appointment_date',
        'state'
    )
    def _check_patient_daily_appointment(self):

        for rec in self:
            if rec.state in ('cancelled', 'no_show'):
                continue

            existing = self.env[
                'clinic.appointment'
            ].search([
                ('patient_id', '=', rec.patient_id.id),
                ('doctor_id', '=', rec.doctor_id.id),
                ('appointment_date', '=', rec.appointment_date),
                ('id', '!=', rec.id),
                ('state', 'not in', ['cancelled', 'no_show']),
            ], limit=1)

            if existing:
                raise ValidationError(
                    "This patient already has an appointment "
                    "with this doctor on the same day."
                )


    @api.model
    def _lock_doctor_calendars(self, doctor_ids):
        doctors = self.env['clinic.doctor'].browse(sorted(set(doctor_ids)))
        doctors.flush_recordset(['write_date'])
        for doctor in doctors:
            self.env.cr.execute(
                "UPDATE clinic_doctor SET write_date = write_date WHERE id = %s",
                [doctor.id],
            )

    @api.model_create_multi
    def create(self, vals_list):
        default_doctor = (
            self.default_get(['doctor_id']).get('doctor_id')
            if any('doctor_id' not in vals for vals in vals_list) else False
        )
        doctor_ids = [
            vals.get('doctor_id', default_doctor) for vals in vals_list
            if vals.get('doctor_id', default_doctor)
        ]
        if doctor_ids:
            self._lock_doctor_calendars(doctor_ids)
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env[
                    'ir.sequence'
                ].next_by_code(
                    'clinic.appointment'
                ) or 'New'

        return super().create(vals_list)

    def write(self, vals):
        if set(vals).intersection({'doctor_id', 'patient_id', 'appointment_date',
                                   'start_time', 'end_time', 'state'}):
            doctor_ids = self.mapped('doctor_id').ids
            if vals.get('doctor_id'):
                doctor_ids.append(vals['doctor_id'])
            if doctor_ids:
                self._lock_doctor_calendars(doctor_ids)
        return super().write(vals)


    def action_reschedule_appointment(self):
        self.ensure_one()

        if self.state in ('in_consultation', 'done', 'cancelled', 'no_show'):
            raise UserError(
                "You cannot reschedule an ongoing, completed, cancelled, "
                "or missed appointment."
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

            if rec.appointment_date != fields.Date.context_today(rec):
                raise UserError("Check In is available only on the appointment date.")

            rec.state = 'checked_in'

    def action_mark_no_show(self):
        for rec in self:

            if rec.state != 'confirmed':
                raise UserError(
                    "Only confirmed appointments can be marked as No Show."
                )

            rec.state = 'no_show'

    def action_start_consultation(self):
        self.ensure_one()

        if self.state != 'checked_in':
            raise UserError(
                "Only checked-in appointments can start consultation."
            )

        if self.appointment_date != fields.Date.context_today(self):
            raise UserError("Start consultation on the appointment date.")

        visit = self.env[
            'clinic.visit'
        ].search([
            ('appointment_id', '=', self.id)
        ], limit=1)

        if not visit:
            visit = self.env['clinic.visit'].create({
                'appointment_id': self.id,
            })

        self.state = 'in_consultation'

        return {
            'type': 'ir.actions.act_window',
            'name': 'Clinic Visit',
            'res_model': 'clinic.visit',
            'res_id': visit.id,
            'view_mode': 'form',
            'view_id': self.env.ref('medi_flow.clinic_visit_form_view').id,
            'target': 'current',
        }

    def action_complete(self):
        for rec in self:

            if rec.state != 'in_consultation':
                raise UserError(
                    "Only appointments in consultation can be completed."
                )

            visit = self.env['clinic.visit'].search([('appointment_id', '=', rec.id)], limit=1)
            if not visit or not (visit.diagnosis or '').strip():
                raise UserError("Enter a diagnosis in the visit before completing the appointment.")
            rec.state = 'done'

    def action_cancel(self):
        for rec in self:

            if rec.state in ('in_consultation', 'done', 'cancelled', 'no_show'):
                raise UserError(
                    "This appointment cannot be cancelled."
                )

            rec.state = 'cancelled'
