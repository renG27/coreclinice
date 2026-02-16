from odoo import models, fields

class ResUsers(models.Model):
    _inherit = 'res.users'

    # Role simplifikasi untuk UI (Admin Klinik vs Dokter vs Staff)
    # Role teknis tetap pakai 'res.groups', field ini hanya helper untuk UX
    clinic_role = fields.Selection([
        ('admin', 'Admin Klinik / Owner'),
        ('doctor', 'Dokter'),
        ('staff', 'Front Desk / Staff'),
        ('patient', 'Pasien / Public User')
    ], string="Role Klinik", default='staff')

    # Link ke Data Dokter (jika dia dokter) - Untuk Module 2 & 3 nanti
    is_doctor = fields.Boolean(compute='_compute_is_doctor', store=True)

    def _compute_is_doctor(self):
        for user in self:
            user.is_doctor = (user.clinic_role == 'doctor')