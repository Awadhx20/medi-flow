from odoo import models ,fields ,api
from odoo.exceptions import ValidationError

class CLinicDoctorSchedule(models.Model):
    _name = "clinic.doctor.schedule"
    _description = "Clinic Doctor Schedule"
    _rec_name = "doctor_id"
    _order = "day_of_week, start_time"

    doctor_id = fields.Many2one(
        'clinic.doctor',
        string="Doctor",
        required=True,
        ondelete="cascade"
    )
    day_of_week = fields.Selection(
        [
            ('sunday', 'Sunday'),
            ('monday', 'Monday'),
            ('tuesday', 'Tuesday'),
            ('wednesday', 'Wednesday'),
            ('thursday', 'Thursday'),
            ('friday', 'Friday'),
            ('saturday', 'Saturday'),
        ],
        string="Day of Week",
        required=True
    )


    start_time=fields.Float(string="start time" ,required=True)
    end_time=fields.Float(string="end time" , required=True)



   



    @api.constrains("start_time", "end_time")
    def _check_end_time(self):
        for rec in self:
            if rec.end_time<=rec.start_time :
                raise ValidationError("End time must be greater than start time!")



    @api.constrains('start_time', 'end_time')
    def _check_time_range(self):
        for record in self:
            if not (0 <= record.start_time < 24):
                raise ValidationError(
                    "Start time must be between 00:00 and 24:00."
                )

            if not (0 < record.end_time <= 24):
                raise ValidationError(
                    "End time must be between 00:00 and 24:00."
                )

            if record.end_time <= record.start_time:
                raise ValidationError(
                    "End time must be greater than start time."
                )


    @api.constrains(
        'doctor_id',
        'day_of_week',
        'start_time',
        'end_time'
    )
    def _check_schedule_overlap(self):
        for rec in self:
            domain = [
                ('doctor_id', '=', rec.doctor_id.id),
                ('day_of_week', '=', rec.day_of_week),
                ('id', '!=', rec.id),
                ('start_time', '<', rec.end_time),
                ('end_time', '>', rec.start_time),
            ]

            overlapping = self.search(domain, limit=1)

            if overlapping:
                raise ValidationError(
                    "Doctor already has a schedule during this time."
                )
                



