from odoo import models ,fields,api 


class ClinicSpecialty(models.Model):
    _name="clinic.specialty"
    _description="Doctor specialty"


    name=fields.Char(string="Name" , required=True , copy=False)
    code=fields.Char(string="code" ,required=True, copy=False)
    description=fields.Text(string="description")
    active=fields.Boolean(string="active" ,default=True)

    _code_unique=models.Constraint('UNIQUE(code)', 'Specialty code must be unique!')



