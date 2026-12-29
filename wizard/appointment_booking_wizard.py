
from odoo import models, fields
from odoo.exceptions import UserError


class ClinicAppointmentWizard(models.TransientModel):
    _name = 'clinic.appointment.wizard'
    _description = 'Appointment Booking Wizard'

    appointment_id = fields.Many2one(
        'clinic.appointment',
        string='Appointment'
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
        required=True,
        default=fields.Date.today
    )

    slot_ids = fields.One2many(
        'clinic.appointment.slot.wizard',
        'wizard_id',
        string='Available Slots'
    )

    selected_slot_id = fields.Many2one(
        'clinic.appointment.slot.wizard',
        string='Selected Time',
        domain="[('wizard_id', '=', id)]",
    )

    def action_generate_slots(self):
        self.ensure_one()

        rec = self

        # 1. Validate required fields
        if not rec.patient_id or not rec.doctor_id:
            raise UserError(
                "Please select a patient and a doctor."
            )

        # 2. Delete old slots and previous selection
        rec.slot_ids.sudo().unlink()
        rec.selected_slot_id = False

        # 3. Check if patient already has an appointment
        # with this doctor on the same date
        patient_appointment = self.env[
            'clinic.appointment'
        ].search([
            ('patient_id', '=', rec.patient_id.id),
            ('doctor_id', '=', rec.doctor_id.id),
            ('appointment_date', '=', rec.appointment_date),
            ('state', '!=', 'cancelled'),
            ('id', '!=', rec.appointment_id.id or 0),
        ], limit=1)

        if patient_appointment:
            raise UserError(
                "This patient already has an appointment "
                "with this doctor on the selected date."
            )

        # 4. Determine appointment day
        day_number = fields.Date.to_date(
            rec.appointment_date
        ).weekday()

        days = {
            0: 'monday',
            1: 'tuesday',
            2: 'wednesday',
            3: 'thursday',
            4: 'friday',
            5: 'saturday',
            6: 'sunday',
        }

        # 5. Find doctor's schedule
        schedules = self.env[
            'clinic.doctor.schedule'
        ].search([
            ('doctor_id', '=', rec.doctor_id.id),
            ('day_of_week', '=', days[day_number]),
        ])

        if not schedules:
            raise UserError(
                "The doctor has no working schedule on this day."
            )

        # 6. Find existing appointments for this doctor
        appointments = self.env[
            'clinic.appointment'
        ].search([
            ('doctor_id', '=', rec.doctor_id.id),
            ('appointment_date', '=', rec.appointment_date),
            ('state', '!=', 'cancelled'),
            ('id', '!=', rec.appointment_id.id or 0),
        ])

        slot_values = []

        # 7. Generate slots every 15 minutes
        for schedule in schedules:

            start_minutes = round(
                schedule.start_time * 60
            )

            end_minutes = round(
                schedule.end_time * 60
            )

            for start in range(
                start_minutes,
                end_minutes,
                15
            ):

                end = start + 15

                if end > end_minutes:
                    continue

                # 8. Check doctor appointment conflicts
                is_available = True

                for appointment in appointments:

                    appointment_start = round(
                        appointment.start_time * 60
                    )

                    appointment_end = round(
                        appointment.end_time * 60
                    )

                    if (
                        appointment_start < end
                        and appointment_end > start
                    ):
                        is_available = False
                        break

                # 9. Add available slot
                if is_available:
                    slot_values.append((0, 0, {
                        'start_time': start / 60,
                        'end_time': end / 60,
                    }))

            rec.sudo().write({
                'slot_ids': slot_values
            })
        if not slot_values:
            raise UserError(
                "No available time slots for this doctor."
            )

        # 11. Reopen the same wizard
        return {
            'type': 'ir.actions.act_window',
            'name': (
                'Edit Appointment'
                if rec.appointment_id
                else 'Book Appointment'
            ),
            'res_model': 'clinic.appointment.wizard',
            'res_id': rec.id,
            'view_mode': 'form',
            'target': 'new',
            'view_id': self.env.ref(
                'medi_flow.view_clinic_appointment_wizard_form'
            ).id,
        }

    def action_confirm_booking(self):
        self.ensure_one()

        rec = self

        if not rec.patient_id or not rec.doctor_id:
            raise UserError(
                "Please select a patient and a doctor."
            )

        if not rec.selected_slot_id:
            raise UserError(
                "Please select an available time."
            )

        if rec.selected_slot_id.wizard_id != rec:
            raise UserError(
                "Invalid selected time."
            )

        values = {
            'patient_id': rec.patient_id.id,
            'doctor_id': rec.doctor_id.id,
            'appointment_date': rec.appointment_date,
            'start_time': rec.selected_slot_id.start_time,
            'end_time': rec.selected_slot_id.end_time,
        }

        if rec.appointment_id:
            rec.appointment_id.write(values)
        else:
            values['state'] = 'confirmed'
            self.env['clinic.appointment'].create(values)

        return {
            'type': 'ir.actions.act_window',
            'name': 'Appointments',
            'res_model': 'clinic.appointment',
            'view_mode': 'list,form',
            'target': 'current',
        }
