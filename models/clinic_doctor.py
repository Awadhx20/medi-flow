from odoo import models,fields,api
from odoo.exceptions import UserError, ValidationError
class ClinicDoctor(models.Model):
    _name="clinic.doctor"
    _rec_name="name"
    _description = "Clinic Doctor"


    name=fields.Char(string="name" ,required=True)
    image=fields.Image(string='photo' )
    specialty_id=fields.Many2one("clinic.specialty" ,  ondelete="restrict", string="Specialty" )
    phone=fields.Char(string="Phone" , required=True , copy=False)
    email=fields.Char(string="Email")
    active=fields.Boolean(string="active" ,default=True)



    user_id = fields.Many2one(
        'res.users',
        string='Related User',
        ondelete='restrict',
        copy=False
    )
    _unique_user = models.Constraint(
        'UNIQUE(user_id)',
        'This user is already linked to another doctor.'
    )
    _phone_unique=models.Constraint("UNIQUE(phone)" , "Phone number already exists!")

    @api.constrains('phone')
    def _check_phone(self):
        for doctor in self:
            phone = doctor.phone or ""
            if len(phone) != 9:
                raise ValidationError("Phone number must be exactly 9 digits.")
            if not phone.isdigit():
                raise UserError("phone must be number")
            if  not phone.startswith('77'):
                raise ValidationError("phone number start with 77")
            
