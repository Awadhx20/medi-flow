from odoo import fields
from odoo.exceptions import UserError
from odoo.tests import TransactionCase


class TestPrescriptionReport(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        today = fields.Date.context_today(cls.env.user)
        day = ('monday', 'tuesday', 'wednesday', 'thursday',
               'friday', 'saturday', 'sunday')[today.weekday()]
        doctor = cls.env['clinic.doctor'].create({'name': 'Report Doctor', 'phone': '778123456'})
        patient = cls.env['clinic.patient'].create({'name': 'Report Patient', 'phone': '778123457'})
        cls.env['clinic.doctor.schedule'].create({
            'doctor_id': doctor.id, 'day_of_week': day, 'start_time': 9, 'end_time': 10,
        })
        appointment = cls.env['clinic.appointment'].create({
            'doctor_id': doctor.id, 'patient_id': patient.id, 'appointment_date': today,
            'start_time': 9, 'end_time': 9.25,
        })
        cls.visit = cls.env['clinic.visit'].create({'appointment_id': appointment.id})

    def test_print_requires_medicine(self):
        with self.assertRaises(UserError):
            self.visit.action_print_prescription()
        self.env['clinic.prescription'].create({'visit_id': self.visit.id})
        with self.assertRaises(UserError):
            self.visit.action_print_prescription()

    def test_report_contains_prescription(self):
        prescription = self.env['clinic.prescription'].create({
            'visit_id': self.visit.id,
            'line_ids': [(0, 0, {
                'medicine_name': 'Example Medicine', 'dosage': 'Example dose',
                'frequency': 'Example frequency', 'duration': 'Example duration',
            })],
        })
        action = self.visit.action_print_prescription()
        self.assertEqual(action['type'], 'ir.actions.report')
        report = self.env.ref('medi_flow.action_report_clinic_prescription')
        html, _ = self.env['ir.actions.report']._render_qweb_html(
            report.report_name, [prescription.id]
        )
        for value in (b'Report Patient', b'Report Doctor', b'Example Medicine',
                      b'Example dose', b'Example frequency', b'Example duration'):
            self.assertIn(value, html)
