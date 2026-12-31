from odoo import models, fields, api
from odoo.exceptions import ValidationError, UserError


class ClinicPatient(models.Model):
    _name = "clinic.patient"
    _description = "Clinic Patient"
    _rec_name = "partner_id"
    _order = "patient_code desc"

   
    partner_id = fields.Many2one(
        "res.partner",
        string="Contact",
        required=True,
        copy=False,
        ondelete="restrict",
        index=True,
    )

    name = fields.Char(
        related="partner_id.name", string="Patient Name", readonly=False, required=True
    )

    phone = fields.Char(related="partner_id.phone", string="Phone", readonly=False)

    email = fields.Char(related="partner_id.email", string="Email", readonly=False)

    image_1920 = fields.Image(
        related="partner_id.image_1920", string="Patient Image", readonly=False
    )

   
    patient_code = fields.Char(
        string="Patient Code", readonly=True, copy=False, index=True
    )

    birth_date = fields.Date(string="Birth Date")

    age = fields.Integer(string="Patient Age", compute="_compute_age")

    gender = fields.Selection(
        [
            ("male", "Male"),
            ("female", "Female"),
        ],
        string="Gender",
    )

    blood_type = fields.Selection(
        [
            ("o+", "O+"),
            ("o-", "O-"),
            ("a+", "A+"),
            ("a-", "A-"),
            ("b+", "B+"),
            ("b-", "B-"),
            ("ab+", "AB+"),
            ("ab-", "AB-"),
        ],
        string="Blood Type",
    )

    active = fields.Boolean(string="Active", default=True)

    
    _partner_unique = models.Constraint(
        "UNIQUE(partner_id)", "This contact already has a patient record!"
    )

    _patient_code_unique = models.Constraint(
        "UNIQUE(patient_code)", "Patient code must be unique!"
    )

  
    @api.constrains("birth_date")
    def _check_patient_birth_date(self):
        today = fields.Date.context_today(self)

        for rec in self:
            if rec.birth_date and rec.birth_date > today:
                raise ValidationError("Birth date cannot be in the future!")

   
    @api.depends("birth_date")
    def _compute_age(self):
        today = fields.Date.context_today(self)

        for rec in self:
            if not rec.birth_date:
                rec.age = 0
                continue

            age = today.year - rec.birth_date.year

            if (today.month, today.day) < (rec.birth_date.month, rec.birth_date.day):
                age -= 1

            rec.age = age

   
    @api.model_create_multi
    def create(self, vals_list):

        for vals in vals_list:

           
            name = vals.get("name")
            phone = (vals.get("phone") or "").strip()

            if not name:
                raise ValidationError("Patient name is required!")

            if not phone:
                raise ValidationError("Patient phone is required!")

           
            existing_patient = self.sudo().with_context(
                active_test=False
            ).search([
                ("partner_id.phone", "=", phone)
            ], limit=1)

            if existing_patient:
                raise ValidationError("This phone number already exists!")

           
            if not vals.get("patient_code"):
                code = self.env["ir.sequence"].next_by_code("clinic.patient")

                if not code:
                    raise UserError("Patient sequence is not configured!")

                vals["patient_code"] = code

           
            partner = self.env["res.partner"].create({
                "name": name,
                "phone": phone,
                "email": vals.get("email"),
                "image_1920": vals.get("image_1920"),
                "is_company": False,
            })

            vals["partner_id"] = partner.id

        return super().create(vals_list)