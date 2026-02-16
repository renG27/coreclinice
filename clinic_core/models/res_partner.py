from odoo import models, fields

class ResPartner(models.Model):
    _inherit = 'res.partner'

    # Penanda bahwa partner ini adalah akun klinik (bukan vendor/customer biasa)
    is_clinic_user = fields.Boolean(string="User Klinik", default=False)
    
    # Relasi ke Pasien (One Account -> Many Patients)
    patient_ids = fields.One2many('medical.patient', 'guardian_partner_id', string="Daftar Pasien")