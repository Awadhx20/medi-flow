from datetime import timedelta

from odoo import fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase


class TestClinicWorkflow(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.day = fields.Date.context_today(cls.env.user)
        cls.doctor = cls.env['clinic.doctor'].create({
            'name': 'Test Doctor', 'phone': '771234567',
        })
        cls.patient = cls.env['clinic.patient'].create({
            'name': 'Test Patient', 'phone': '770000001',
        })
        cls.other_patient = cls.env['clinic.patient'].create({
            'name': 'Second Patient', 'phone': '770000002',
        })
        day_name = ('monday', 'tuesday', 'wednesday', 'thursday',
                    'friday', 'saturday', 'sunday')[cls.day.weekday()]
        cls.env['clinic.doctor.schedule'].create({
            'doctor_id': cls.doctor.id, 'day_of_week': day_name,
            'start_time': 9, 'end_time': 10,
        })

    def make_appointment(self):
        return self.env['clinic.appointment'].create({
            'patient_id': self.patient.id, 'doctor_id': self.doctor.id,
            'appointment_date': self.day, 'start_time': 9, 'end_time': 9.25,
        })

    def test_consultation_and_completion(self):
        appointment = self.make_appointment()
        appointment.action_confirm()
        appointment.action_check_in()
        action = appointment.action_start_consultation()
        visit = self.env['clinic.visit'].browse(action['res_id'])
        self.assertEqual(visit.appointment_id, appointment)
        self.assertEqual(appointment.state, 'in_consultation')
        with self.assertRaises(UserError):
            visit.action_complete_visit()
        visit.diagnosis = 'Example diagnosis'
        visit.action_complete_visit()
        self.assertEqual(appointment.state, 'done')
        with self.assertRaises(UserError):
            appointment.action_reschedule_appointment()

    def test_stale_slot_and_no_show(self):
        appointment = self.make_appointment()
        appointment.action_confirm()
        appointment.action_mark_no_show()
        wizard = self.env['clinic.appointment.wizard'].create({
            'patient_id': self.other_patient.id,
            'doctor_id': self.doctor.id, 'appointment_date': self.day,
        })
        wizard.action_generate_slots()
        slot = wizard.slot_ids.filtered(lambda s: s.start_time == 9)
        self.assertEqual(len(slot), 1)
        wizard.selected_slot_id = slot
        wizard.appointment_date = self.day + timedelta(days=1)
        with self.assertRaises(UserError):
            wizard.action_confirm_booking()
        wizard.appointment_date = self.day
        wizard.action_confirm_booking()
        self.assertEqual(self.env['clinic.appointment'].search_count([
            ('patient_id', '=', self.other_patient.id),
            ('appointment_date', '=', self.day),
        ]), 1)

    def test_schedule_accepts_midnight_end(self):
        day_name = ('monday', 'tuesday', 'wednesday', 'thursday',
                    'friday', 'saturday', 'sunday')[self.day.weekday()]
        schedule = self.env['clinic.doctor.schedule'].create({
            'doctor_id': self.doctor.id, 'day_of_week': day_name,
            'start_time': 23, 'end_time': 24,
        })
        self.assertEqual(schedule.end_time, 24)
        with self.assertRaises(ValidationError):
            schedule.end_time = 25

    def test_visit_cannot_be_reassigned_or_cancelled_during_consultation(self):
        appointment = self.make_appointment()
        appointment.action_confirm()
        appointment.action_check_in()
        action = appointment.action_start_consultation()
        visit = self.env['clinic.visit'].browse(action['res_id'])
        other = self.env['clinic.appointment'].create({
            'patient_id': self.other_patient.id, 'doctor_id': self.doctor.id,
            'appointment_date': self.day, 'start_time': 9.25, 'end_time': 9.5,
        })
        with self.assertRaises(UserError):
            appointment.action_cancel()
        with self.assertRaises(UserError):
            visit.write({'appointment_id': other.id})
        self.assertEqual(visit.appointment_id, appointment)
        self.assertEqual(appointment.state, 'in_consultation')

    def test_patient_can_rebook_after_no_show(self):
        appointment = self.make_appointment()
        appointment.action_confirm()
        appointment.action_mark_no_show()
        wizard = self.env['clinic.appointment.wizard'].create({
            'patient_id': self.patient.id, 'doctor_id': self.doctor.id,
            'appointment_date': self.day,
        })
        wizard.action_generate_slots()
        wizard.selected_slot_id = wizard.slot_ids.filtered(lambda s: s.start_time == 9)
        wizard.action_confirm_booking()
        self.assertEqual(self.env['clinic.appointment'].search_count([
            ('patient_id', '=', self.patient.id), ('state', '=', 'confirmed'),
        ]), 1)


    def test_check_in_requires_appointment_date(self):
        tomorrow = self.day + timedelta(days=1)
        day_name = ('monday', 'tuesday', 'wednesday', 'thursday',
                    'friday', 'saturday', 'sunday')[tomorrow.weekday()]
        self.env['clinic.doctor.schedule'].create({
            'doctor_id': self.doctor.id, 'day_of_week': day_name,
            'start_time': 9, 'end_time': 10,
        })
        appointment = self.env['clinic.appointment'].create({
            'patient_id': self.patient.id, 'doctor_id': self.doctor.id,
            'appointment_date': tomorrow, 'start_time': 9, 'end_time': 9.25,
        })
        appointment.action_confirm()
        with self.assertRaises(UserError):
            appointment.action_check_in()
        self.assertEqual(appointment.state, 'confirmed')

    def test_previous_visits_excludes_current_visit(self):
        appointment = self.make_appointment()
        appointment.action_confirm()
        appointment.action_check_in()
        action = appointment.action_start_consultation()
        visit = self.env['clinic.visit'].browse(action['res_id'])
        yesterday = self.day - timedelta(days=1)
        day_name = ('monday', 'tuesday', 'wednesday', 'thursday',
                    'friday', 'saturday', 'sunday')[yesterday.weekday()]
        self.env['clinic.doctor.schedule'].create({
            'doctor_id': self.doctor.id, 'day_of_week': day_name,
            'start_time': 9, 'end_time': 10,
        })
        previous_appointment = self.env['clinic.appointment'].create({
            'patient_id': self.patient.id, 'doctor_id': self.doctor.id,
            'appointment_date': yesterday, 'start_time': 9, 'end_time': 9.25,
            'state': 'done',
        })
        previous = self.env['clinic.visit'].create({
            'appointment_id': previous_appointment.id, 'diagnosis': 'Previous diagnosis',
        })
        history = self.env['clinic.visit'].search(visit.action_view_previous_visits()['domain'])
        self.assertIn(previous, history)
        self.assertNotIn(visit, history)
